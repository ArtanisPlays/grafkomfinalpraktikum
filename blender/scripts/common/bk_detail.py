"""Detail umum yang dipakai lebih dari satu paket (dimodelkan langsung di Blender).

- corrugated_patch : lembaran seng gelombang di atas bidang atap (boleh bidang bengkok)
- remove_top_faces : hapus muka atas pelat atap lama yang tertutup lembaran baru
- copy_material    : salinan material dengan perubahan kecil
- text_mesh        : huruf 3D dari font Arial (papan nama kecil, mis. "APAR")

Semua koordinat dalam ruang Three (Y atas, Z selatan).
"""

import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import bk_util as U

RIB = 0.19   # jarak rusuk seng, sama dengan bump map roofMetal di materials.js
AMP = 0.018  # tinggi gelombang


def copy_material(src, name, strip_normal=False, double=None):
    """Salin material; strip_normal membuang normal map (beserta Mapping-nya)."""
    mat = src.copy()
    mat.name = name
    nt = mat.node_tree
    if strip_normal:
        for node in [n for n in nt.nodes if n.type == "NORMAL_MAP"]:
            links = node.inputs["Color"].links
            tex = links[0].from_node if links else None
            nt.nodes.remove(node)
            if tex is not None:
                ups = [lk.from_node for lk in tex.inputs["Vector"].links]
                nt.nodes.remove(tex)
                prune_unused(nt, ups)
    if double is not None:
        mat.use_backface_culling = not double
    mat["detail_blender"] = True
    return mat


def prune_unused(nt, nodes):
    """Hapus node (Mapping, Texture Coordinate) yang tidak lagi dipakai node lain."""
    for n in nodes:
        if n.name not in nt.nodes or any(o.links for o in n.outputs):
            continue
        ups = [lk.from_node for i in n.inputs for lk in i.links]
        nt.nodes.remove(n)
        prune_unused(nt, ups)


def new_material(name, color, rough, metal=0.0, double=False, emission=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = U.hex_lin(color)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emission:
        bsdf.inputs["Emission Color"].default_value = U.hex_lin(emission[0])
        bsdf.inputs["Emission Strength"].default_value = emission[1]
    mat.diffuse_color = U.hex_lin(color)
    mat.roughness = rough
    mat.metallic = metal
    mat.use_backface_culling = not double
    mat["detail_blender"] = True
    return mat


def corrugated_patch(bm, uvl, corners, rib_axis, rows=2, lift=0.044, lap=0.0, uv_size=3.8):
    """Tambahkan lembaran seng di atas bidang bilinear corners = (P00, P10, P11, P01).

    P00->P10 adalah arah melintang rusuk (profil gelombang), P00->P01 arah turunnya air
    (rusuk sejajar arah ini). rib_axis: 0 bila profil mengikuti X dunia, 2 bila Z dunia
    (supaya fase rusuk sama dengan tekstur yang UV-nya metrik dunia).
    lift: jarak dari permukaan acuan (setengah tebal pelat + celah kecil).
    lap : perpanjangan di kedua ujung arah turun air (lembaran saling menumpang).
    """
    P00, P10, P11, P01 = (Vector(c) for c in corners)
    across = (P10 - P00).length
    n_cols = max(2, int(round(across / RIB * 8)))
    verts = []
    for i in range(rows):
        t = i / (rows - 1)
        a = P00.lerp(P01, t)
        b = P10.lerp(P11, t)
        slope = (P01 - P00).lerp(P11 - P10, 0.5).normalized()
        a = a + slope * (-lap if i == 0 else lap if i == rows - 1 else 0)
        b = b + slope * (-lap if i == 0 else lap if i == rows - 1 else 0)
        row = []
        for j in range(n_cols + 1):
            s = j / n_cols
            p = a.lerp(b, s)
            # normal lokal patch
            du = (P10 - P00).lerp(P11 - P01, t)
            dv = (P01 - P00).lerp(P11 - P10, s)
            n = du.cross(dv).normalized()
            if n.y < 0:
                n = -n
            w = p[rib_axis]
            h = AMP * (0.5 + 0.5 * math.cos(2 * math.pi * w / RIB))
            q = p + n * (lift + h)
            row.append((bm.verts.new(U.t2b(np.array([[q.x, q.y, q.z]]))[0]), w, t))
        verts.append(row)
    L = (P01 - P00).length + 2 * lap
    for i in range(rows - 1):
        for j in range(n_cols):
            quad = (verts[i][j], verts[i][j + 1], verts[i + 1][j + 1], verts[i + 1][j])
            f = bm.faces.new([v[0] for v in quad])
            f.smooth = True
            for loop, (_, w, t) in zip(f.loops, quad):
                loop[uvl].uv = (w / uv_size, t * L / uv_size)
    return n_cols


def finish_mesh(bm, name, mat):
    bm.normal_update()
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    me.shade_smooth()
    return me


def remove_top_faces(objects, mat, min_height=2.5):
    """Hapus muka atas (normal ke atas) pelat bermaterial mat di atas min_height."""
    n = 0
    for o in objects:
        if o.type != "MESH" or not o.data.materials or o.data.materials[0] != mat:
            continue
        bm = bmesh.new()
        bm.from_mesh(o.data)
        top = [f for f in bm.faces if f.normal.z > 0.5 and f.calc_center_median().z > min_height]
        n += len(top)
        bmesh.ops.delete(bm, geom=top, context="FACES")
        bm.to_mesh(o.data)
        bm.free()
    return n


def text_mesh(text, size, name, mat, depth=0.002, align="CENTER"):
    """Huruf 3D (font Arial Bold Windows bila ada), dikembalikan sebagai mesh Blender
    dengan teks di bidang XZ Blender menghadap -Y (dinding Three yang menghadap +Z)."""
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = text
    cu.size = size
    cu.extrude = depth / 2
    cu.align_x = align
    cu.align_y = "CENTER"
    font = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "arialbd.ttf")
    if os.path.exists(font):
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    tmp = bpy.data.objects.new(name + "_tmp", cu)
    bpy.context.scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    # kurva teks ada di bidang XY Blender menghadap +Z; putar +90 derajat di X supaya
    # berdiri di bidang XZ menghadap -Y (= +Z Three)
    me.transform(Matrix.Rotation(math.pi / 2, 4, "X"))
    me.materials.clear()
    me.materials.append(mat)
    return me
