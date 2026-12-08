"""Detail Wing A yang dimodelkan langsung di Blender (di atas geometri prosedural).

Semua angka dalam ruang Three (Y atas, Z selatan) dan diambil dari layoutSpec.js atau
dari builder asalnya (building.js, details.js) supaya menempel tepat di permukaannya.

1. Bevel hidup pada dinding, balok, plint, dan dinding merah
2. Lembaran seng gelombang sungguhan di atas pelat atap (rusuk 19 cm, sama dengan tekstur)
3. List plafon kayu di setiap sambungan panel plafon (1,25 m)
4. Fitting pintu kaca kantor: patch fitting atas/bawah, floor spring, kunci
5. Gagang pintu kayu kantor (sisi Wing B) dan sakelar/stopkontak dinding
6. Tutup ujung talang selatan
"""

import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector

import bk_mesh as BM
import bk_util as U

PREFIX = "WA"


def roof_y(z):
    """Tinggi plafon Wing A (sama dengan getMainHallRoofY di building.js)."""
    if z >= 3.5:
        return 3.15 + (8.5 - z) / 5.0 * (5.45 - 3.15)
    if z >= -1.8:
        return 5.45 + (3.5 - z) / 5.3 * (7.0 - 5.45)
    return 7.0 + (-1.8 - z) / 4.7 * (7.45 - 7.0)


def new_material(name, color, rough, metal=0.0, copy_from=None, double=False):
    if copy_from is not None:
        mat = copy_from.copy()
        mat.name = name
    else:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = U.hex_lin(color)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        mat.diffuse_color = U.hex_lin(color)
    mat.use_backface_culling = not double
    mat["detail_blender"] = True
    return mat


# ---------------------------------------------------------------------------
# 1. Bevel
# ---------------------------------------------------------------------------
BEVEL = {
    # material: lebar bevel (m)
    "plester_putih": 0.012,
    "balok_oranye": 0.01,
    "dinding_merah": 0.008,
    "beton_plint": 0.015,
    "laminasi_putih": 0.004,
    "kayu_gelap": 0.004,
    "kabinet_putih": 0.004,
}


NO_BEVEL_LABELS = {"kolom", "lampu"}  # silinder sudah halus; bevel hanya menambah segitiga


def apply_bevels(imp):
    n = 0
    for ob in imp.objects:
        if ob.type != "MESH" or ob.get("dynamic") or not ob.data.materials:
            continue
        if ob.get("bk_label") in NO_BEVEL_LABELS:
            continue
        base = ob.data.materials[0].name[len(PREFIX) + 5:]
        if base in BEVEL:
            U.add_bevel(ob, width=BEVEL[base])
            n += 1
    U.log(f"bevel pada {n} objek")


# ---------------------------------------------------------------------------
# 2. Seng gelombang
# ---------------------------------------------------------------------------
RIB = 0.19      # jarak rusuk (m), sama dengan bump map roofMetal
AMP = 0.018     # tinggi gelombang
ROOF_OFF = 0.26  # atap seng berada 0,26 m di atas plafon (building.js)
SLAB_T = 0.08


def corrugated_roof(imp, spec):
    mh = spec["wings"]["mainHall"]
    x0, x1 = mh["minX"] - 0.35, mh["maxX"] + 0.25
    segs = [(8.7, 3.5), (3.5, -1.8), (-1.8, -6.7)]
    src = U.find_material(PREFIX, "atap_seng")
    mat = new_material(f"{PREFIX}_mat_atap_seng_gelombang", None, 0.52, copy_from=src, double=True)
    # warna saja: rusuk sekarang geometri, normal map rusuk tidak dipakai lagi
    nt = mat.node_tree
    for node in [n for n in nt.nodes if n.type in ("NORMAL_MAP",)]:
        tex_in = node.inputs["Color"].links[0].from_node if node.inputs["Color"].links else None
        nt.nodes.remove(node)
        if tex_in is not None:
            for lk in list(tex_in.inputs["Vector"].links):
                mp = lk.from_node
                if mp.type == "MAPPING":
                    for l2 in list(mp.inputs["Vector"].links):
                        nt.nodes.remove(l2.from_node)
                    nt.nodes.remove(mp)
            nt.nodes.remove(tex_in)

    nx = int(round((x1 - x0) / RIB * 8))
    xs = np.linspace(x0, x1, nx + 1)
    h = AMP * (0.5 + 0.5 * np.cos(2 * np.pi * xs / RIB))   # puncak di kelipatan 19 cm
    dh = -AMP * np.pi / RIB * np.sin(2 * np.pi * xs / RIB)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    lap = 0.04  # lembaran saling menumpang di patahan atap
    for z1, z2 in segs:
        y1, y2 = roof_y(z1) + ROOF_OFF, roof_y(z2) + ROOF_OFF
        d = Vector((0, y2 - y1, z2 - z1))
        L = d.length
        s = d.normalized()
        n = Vector((0, s.z, -s.y))   # normal ke atas
        if n.y < 0:
            n = -n
        mid = Vector((0, (y1 + y2) / 2, (z1 + z2) / 2))
        rows = []
        for t in (-L / 2 - lap, L / 2 + lap):
            row = []
            for x, hh in zip(xs, h):
                p = mid + Vector((x, 0, 0)) + s * t + n * (SLAB_T / 2 + 0.004 + hh)
                row.append(bm.verts.new(U.t2b(np.array([[p.x, p.y, p.z]]))[0]))
            rows.append(row)
        for j in range(nx):
            f = bm.faces.new((rows[0][j], rows[0][j + 1], rows[1][j + 1], rows[1][j]))
            f.smooth = True
            tv = (0.0, L + 2 * lap)
            for loop, (u, v) in zip(f.loops, ((xs[j], tv[0]), (xs[j + 1], tv[0]), (xs[j + 1], tv[1]), (xs[j], tv[1]))):
                loop[uvl].uv = (u / 3.8, v / 3.8)
    bm.normal_update()
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    me = bpy.data.meshes.new(f"{PREFIX}_atap_seng_gelombang")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    me.shade_smooth()
    ob = bpy.data.objects.new(f"{PREFIX}_atap_gable_seng_gelombang", me)
    imp.link(ob, "atap_gable")
    ob["detail_blender"] = True

    # Muka atas pelat atap lama tertutup lembaran baru: hapus supaya tidak z-fighting
    for o in imp.objects:
        if o.type == "MESH" and o.get("bk_label") == "atap_gable" and o.data.materials and \
                o.data.materials[0] == src:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            top = [f for f in bm.faces if f.normal.z > 0.5 and f.calc_center_median().z > 2.8]
            bmesh.ops.delete(bm, geom=top, context="FACES")
            bm.to_mesh(o.data)
            bm.free()
    U.log(f"seng gelombang: {nx} kolom x {len(segs)} bidang")


# ---------------------------------------------------------------------------
# 3. List plafon
# ---------------------------------------------------------------------------
PANEL = 1.25


def ceiling_battens(imp, spec):
    mh = spec["wings"]["mainHall"]
    gap = mh["skylightGap"]
    x0, x1 = mh["minX"] - 0.35, mh["maxX"] + 0.25
    mat = new_material(f"{PREFIX}_mat_list_plafon", "#5e4130", 0.62)
    b = BM.MeshBuilder(f"{PREFIX}_list_plafon", tile={})
    # (xmin, xmax, z_awal, z_akhir)
    pieces = [
        (x0, x1, 8.7, 3.5),
        (x0, x1, -1.8, -6.7),
        (x0, gap["minX"], 3.5, -1.8),
        (gap["maxX"], x1, 3.5, -1.8),
        (gap["minX"], gap["maxX"], 3.5, gap["maxZ"]),
        (gap["minX"], gap["maxX"], gap["minZ"], -1.8),
    ]
    count = 0
    for xa, xb, za, zb in pieces:
        ya, yb = roof_y(za), roof_y(zb)
        L = math.hypot(zb - za, yb - ya)
        ang = math.atan2(yb - ya, zb - za)
        # normal pelat (sumbu Y lokal setelah rotasi X = -ang), dipilih yang menghadap ke bawah
        ny, nz = math.cos(ang), -math.sin(ang)
        if ny > 0:
            ny, nz = -ny, -nz
        off = 0.025 + 0.009   # setengah tebal plafon + setengah tebal list
        cy, cz = (ya + yb) / 2 + ny * off, (za + zb) / 2 + nz * off
        k0 = math.ceil((xa + 0.05) / PANEL)
        k1 = math.floor((xb - 0.05) / PANEL)
        for k in range(k0, k1 + 1):
            b.box(0.045, 0.018, L - 0.02, mat.name, pos=(k * PANEL, cy, cz), rot=(-ang, 0, 0))
            count += 1
    ob = U.detail_object(imp, b, f"{PREFIX}_atap_gable_list_plafon", "atap_gable", {mat.name: mat})
    U.log(f"list plafon: {count} batang")
    return ob


# ---------------------------------------------------------------------------
# 4-6. Pintu, gagang, sakelar, talang
# ---------------------------------------------------------------------------
def hardware(imp, spec):
    alu = U.find_material(PREFIX, "frame_alu")
    ss = U.find_material(PREFIX, "stainless")
    dark = U.find_material(PREFIX, "steel_dark")
    pvc = U.find_material(PREFIX, "pvc_2") or U.find_material(PREFIX, "pvc")
    gut = U.find_material(PREFIX, "gutter")
    sock = U.find_material(PREFIX, "socket_dark")
    mats = {m.name: m for m in (alu, ss, dark, pvc, gut, sock) if m}
    b = BM.MeshBuilder(f"{PREFIX}_perangkat", tile={})

    off = spec["officeRoom"]
    # Pintu kaca ganda di relung (x 3,91..4,77; z -4,6): dua daun 0,42 x 2,25 m
    for cx, hinge in ((4.12, 3.93), (4.56, 4.75)):
        for y in (0.045, 2.235):
            b.box(0.2, 0.065, 0.05, alu.name, pos=(cx + (hinge - cx) * 0.45, y, -4.6), bevel=0.006)
        b.box(0.3, 0.008, 0.1, ss.name, pos=(hinge + (cx - hinge) * 0.2, 0.004, -4.6), bevel=0.002)
    b.box(0.07, 0.09, 0.045, alu.name, pos=(4.34, 0.07, -4.6), bevel=0.005)   # kunci lantai

    # Pintu kaca di modul pertama dinding selatan kantor (x 4,8..6,04; z -2,2)
    bay = (off["maxX"] - off["minX"]) / 5
    cx = off["minX"] + bay / 2
    w = bay - 0.08
    for sx in (-1, 1):
        for y in (0.05, 2.23):
            b.box(0.2, 0.065, 0.05, alu.name, pos=(cx + sx * (w / 2 - 0.12), y, off["maxZ"]), bevel=0.006)
    b.box(0.3, 0.008, 0.1, ss.name, pos=(cx - w / 2 + 0.2, 0.004, off["maxZ"]), bevel=0.002)

    # Gagang tuas pintu kayu ganda dinding timur kantor (x = 11,0; z -5,66 / -4,94)
    for z, sz in ((-5.66, 1), (-4.94, -1)):
        for side in (-1, 1):
            x = off["maxX"] + side * 0.115
            b.box(0.012, 0.16, 0.05, ss.name, pos=(x, 1.02, z + sz * 0.25), bevel=0.004)
            b.cylinder(0.009, 0.009, 0.03, ss.name, seg=10,
                       pos=(x + side * 0.015, 1.06, z + sz * 0.25), rot=(0, 0, math.pi / 2))
            # tuas sejajar daun pintu, mengarah ke sisi engsel
            b.box(0.02, 0.018, 0.12, ss.name, pos=(x + side * 0.03, 1.06, z + sz * 0.2), bevel=0.006)

    # Sakelar & stopkontak di dinding relung (muka selatan z = -4,20)
    zf = -4.28 + 0.08 + 0.006
    for x, y, kind in ((2.25, 1.35, "saklar"), (2.42, 1.35, "saklar"), (2.25, 0.32, "stop")):
        b.box(0.085, 0.085, 0.012, pvc.name, pos=(x, y, zf), bevel=0.003)
        if kind == "saklar":
            b.box(0.03, 0.045, 0.006, pvc.name, pos=(x, y, zf + 0.008), bevel=0.002)
        else:
            b.cylinder(0.022, 0.022, 0.006, dark.name, seg=16, pos=(x, y, zf + 0.007), rot=(math.pi / 2, 0, 0))
    # Panel sakelar lampu aula di samping panel listrik (dinding barat laut, muka x = -13,87)
    xf = spec["wings"]["mainHall"]["minX"] + 0.13 + 0.006
    for i in range(4):
        b.box(0.012, 0.085, 0.085, pvc.name, pos=(xf, 1.4, -2.55 + i * 0.1), bevel=0.003)
        b.box(0.006, 0.045, 0.03, pvc.name, pos=(xf + 0.008, 1.4, -2.55 + i * 0.1), bevel=0.002)

    # Tutup ujung talang kotak selatan
    mh = spec["wings"]["mainHall"]
    yEave = roof_y(8.7) + ROOF_OFF - 0.06
    for x in (mh["minX"] - 0.35, mh["maxX"] + 0.25):
        b.box(0.008, 0.13, 0.16, gut.name, pos=(x + (0.004 if x < 0 else -0.004), yEave - 0.005, 8.8))

    U.detail_object(imp, b, f"{PREFIX}_kantor_perangkat", "kantor", mats)


def apply(imp, spec):
    apply_bevels(imp)
    corrugated_roof(imp, spec)
    ceiling_battens(imp, spec)
    hardware(imp, spec)
