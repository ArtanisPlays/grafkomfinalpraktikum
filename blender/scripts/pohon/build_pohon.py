"""Paket pohon (PH_): pohon peneduh dari model CC0 Poly Haven "tree_small_02", dibuat ringan untuk real-time.

Model aslinya 2 juta segitiga (sekitar 31 ribu daun berupa geometri). Di sini:
  - setiap daun yang disimpan diganti satu kartu (2 segitiga) yang menutupi daun itu persis:
    posisi sudut kartu dihitung dari pemetaan UV -> 3D daun tersebut, bentuk daun dari alfa tekstur;
  - hanya sebagian daun disimpan lalu diperbesar, supaya kanopi tetap rimbun;
  - normal daun diarahkan keluar dari pusat kanopi (bayangan lembut seperti kanopi sungguhan);
  - batang dan ranting di-decimate.

Jalankan dari root repo (aset diunduh otomatis ke folder cache sementara):

    blender -b --factory-startup --python blender/scripts/pohon/build_pohon.py

Hasil:
    blender/pohon.blend
    praktikum-threejs-06/public/models/pohon.glb   node PH_pohon (dekat) dan PH_pohon_jauh, pangkal batang di titik nol
"""
import json
import os
import random
import tempfile
import urllib.request

import bmesh
import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT_BLEND = os.path.join(REPO, "blender", "pohon.blend")
OUT_GLB = os.path.join(REPO, "praktikum-threejs-06", "public", "models", "pohon.glb")
CACHE = os.path.join(tempfile.gettempdir(), "grafkom_polyhaven", "tree_small_02")
ASSET = "tree_small_02"
UA = {"User-Agent": "grafkom-asset-fetch"}

# dua tingkat detail: (akhiran nama, bagian daun disimpan, pembesaran kartu, segitiga kayu)
LEVELS = [("", 0.27, 2.15, 4000), ("_jauh", 0.07, 3.6, 1100)]
SEED = 7


def fetch(url, path):
    if os.path.isfile(path):
        return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    print("unduh", url)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA)) as r, open(path + ".part", "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    os.replace(path + ".part", path)
    return path


def download():
    files = json.load(urllib.request.urlopen(urllib.request.Request(f"https://api.polyhaven.com/files/{ASSET}", headers=UA)))
    g = files["gltf"]["1k"]["gltf"]
    gltf = fetch(g["url"], os.path.join(CACHE, os.path.basename(g["url"])))
    for rel, v in g["include"].items():
        fetch(v["url"], os.path.join(CACHE, rel))
    alpha = fetch(files["leaves_alpha"]["1k"]["png"]["url"], os.path.join(CACHE, "textures", "leaves_alpha_1k.png"))
    return gltf, alpha


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def set_active(ob):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)


# ---------------------------------------------------------------------------
# Daun -> kartu
# ---------------------------------------------------------------------------

def leaf_cards(leaves, keep, leaf_scale, name):
    """Ganti tiap pulau daun dengan satu kartu yang menutupi bounding box UV-nya."""
    rng = random.Random(SEED)
    src = bmesh.new()
    src.from_mesh(leaves.data)
    uvl = src.loops.layers.uv.active
    seen = set()
    cards = []
    for f0 in src.faces:
        if f0 in seen:
            continue
        comp, stack = [], [f0]
        while stack:
            f = stack.pop()
            if f in seen:
                continue
            seen.add(f)
            comp.append(f)
            stack += [g for e in f.edges for g in e.link_faces if g not in seen]
        if rng.random() > keep:
            continue
        pts, uvs = [], []
        for f in comp:
            for lp in f.loops:
                pts.append(lp.vert.co[:])
                uvs.append(lp[uvl].uv[:])
        pts, uvs = np.array(pts), np.array(uvs)
        # P = O + A u + B v (kuadrat terkecil)
        m = np.c_[np.ones(len(uvs)), uvs]
        coef, *_ = np.linalg.lstsq(m, pts, rcond=None)
        if np.linalg.norm(np.cross(coef[1], coef[2])) < 1e-8:
            continue
        lo, hi = uvs.min(0), uvs.max(0)
        corners_uv = [(lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])]
        corners = [coef[0] + coef[1] * u + coef[2] * v for u, v in corners_uv]
        c = np.mean(corners, axis=0)
        corners = [c + (p - c) * leaf_scale for p in corners]
        cards.append((corners, corners_uv))
    src.free()

    me = bpy.data.meshes.new(name)
    b = bmesh.new()
    uv = b.loops.layers.uv.new("UVMap")
    for corners, cuv in cards:
        vs = [b.verts.new(Vector(p)) for p in corners]
        f = b.faces.new(vs)
        for lp, t in zip(f.loops, cuv):
            lp[uv].uv = t
    b.to_mesh(me)
    b.free()
    ob = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.matrix_world = leaves.matrix_world.copy()

    # normal keluar dari pusat kanopi (elipsoid), dicampur sedikit dengan normal kartu
    co = np.array([v.co[:] for v in me.vertices])
    ctr = co.mean(0)
    half = (co.max(0) - co.min(0)) / 2
    normals = []
    for v in me.vertices:
        d = (np.array(v.co[:]) - ctr) / np.maximum(half, 1e-3)
        n = d / max(np.linalg.norm(d), 1e-6)
        normals.append(tuple(n))
    me.normals_split_custom_set_from_vertices(normals)
    return ob, len(cards)


# ---------------------------------------------------------------------------
# Material
# ---------------------------------------------------------------------------

def leaf_texture(diff_path, alpha_path):
    """Diffuse + alfa: latar hitam atlas dan padding peta alfa dibuang."""
    d = bpy.data.images.load(diff_path)
    a = bpy.data.images.load(alpha_path)
    w, h = d.size
    if tuple(a.size) != (w, h):
        a.scale(w, h)
    pd = np.empty(w * h * 4, np.float32)
    pa = np.empty(w * h * 4, np.float32)
    d.pixels.foreach_get(pd)
    a.pixels.foreach_get(pa)
    pd, pa = pd.reshape(-1, 4), pa.reshape(-1, 4)
    lum = pd[:, :3].max(1)
    pd[:, 3] = np.clip((lum - 0.035) / 0.05, 0, 1) * (pa[:, 0] > 0.5)
    img = bpy.data.images.new("PH_daun", w, h, alpha=True)
    img.pixels.foreach_set(pd.ravel())
    path = os.path.join(tempfile.gettempdir(), "PH_daun.png")
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    img.source = "FILE"
    img.filepath = path
    img.reload()
    img.pack()
    bpy.data.images.remove(a)
    return img


def make_material(name, diff_img, nor_path=None, alpha=False, rough=0.8):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = diff_img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if alpha:
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        mat.surface_render_method = "DITHERED"
        mat.use_backface_culling = False
    if nor_path:
        ni = bpy.data.images.load(nor_path)
        ni.colorspace_settings.name = "Non-Color"
        ni.scale(512, 512)
        ni.pack()
        nt_ = nt.nodes.new("ShaderNodeTexImage")
        nt_.image = ni
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(nt_.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    mat["bagian"] = "daun" if alpha else "kayu"
    return mat


def wood_level(src, target, name, mats):
    ob = src.copy()
    ob.data = src.data.copy()
    bpy.context.scene.collection.objects.link(ob)
    ob.name = ob.data.name = name
    set_active(ob)
    d = ob.modifiers.new("Kurangi", "DECIMATE")
    d.ratio = min(1.0, target / tris(ob))
    bpy.ops.object.modifier_apply(modifier="Kurangi")
    for slot in ob.material_slots:
        slot.material = mats["batang" if slot.material.name.endswith("trunk") else "ranting"]
    return ob


def main():
    gltf, alpha_path = download()
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    bpy.ops.import_scene.gltf(filepath=gltf)
    src = next(o for o in bpy.data.objects if o.type == "MESH")
    set_active(src)
    bpy.ops.mesh.separate(type="MATERIAL")
    parts = {o.active_material.name: o for o in bpy.data.objects if o.type == "MESH"}
    leaves = parts[f"{ASSET}_leaves"]
    trunk, branches = parts[f"{ASSET}_trunk"], parts[f"{ASSET}_branches"]
    set_active(trunk)
    branches.select_set(True)
    bpy.ops.object.join()
    wood_src = bpy.context.object

    tex = os.path.join(CACHE, "textures")
    leaf_img = leaf_texture(os.path.join(tex, f"{ASSET}_leaves_diff_1k.jpg"), alpha_path)
    leaf_mat = make_material("PH_pohon_daun", leaf_img, os.path.join(tex, f"{ASSET}_leaves_nor_gl_1k.jpg"), alpha=True, rough=0.65)
    mats = {}
    for kind, stem in (("batang", ASSET), ("ranting", f"{ASSET}_branch")):
        img = bpy.data.images.load(os.path.join(tex, f"{stem}_diff_1k.jpg"))
        img.pack()
        mats[kind] = make_material(f"PH_pohon_{kind}", img, os.path.join(tex, f"{stem}_nor_gl_1k.jpg"), rough=0.9)

    zmin = min((wood_src.matrix_world @ v.co).z for v in wood_src.data.vertices)
    keep_objs, report = [], []
    for suffix, keep, scale, wood_tris in LEVELS:
        cards, n = leaf_cards(leaves, keep, scale, f"PH_pohon{suffix}_daun")
        cards.data.materials.append(leaf_mat)
        wood = wood_level(wood_src, wood_tris, f"PH_pohon{suffix}_kayu", mats)
        root = bpy.data.objects.new(f"PH_pohon{suffix}", None)
        bpy.context.scene.collection.objects.link(root)
        for o in (wood, cards):
            o.parent = root
            o.location.z -= zmin
        keep_objs += [root, wood, cards]
        report.append(f"PH_pohon{suffix}: {n} kartu daun ({tris(cards)} segitiga), kayu {tris(wood)}")
    for o in list(bpy.data.objects):
        if o not in keep_objs:
            bpy.data.objects.remove(o)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.context.view_layer.update()
    for root in [o for o in keep_objs if o.type == "EMPTY"]:
        root["tinggi"] = round(max((c.matrix_world @ Vector(b)).z for c in root.children for b in c.bound_box), 3)

    os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format="GLB", export_yup=True, export_extras=True,
                              export_apply=True, export_image_format="AUTO", export_normals=True, export_texcoords=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, compress=True)
    for line in report:
        print("[POHON]", line)


main()
