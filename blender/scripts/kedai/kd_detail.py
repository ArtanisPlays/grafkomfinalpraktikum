"""Detail kedai yang dimodelkan langsung di Blender (di atas geometri prosedural).

Angka dalam ruang Three (Y atas, Z selatan), diambil dari layoutSpec.js (stalls) dan
stalls.js. Posisi dipilih di bidang dinding yang kosong (diperiksa dengan BVH saat build,
lihat log "tabrakan").

0. Perbaikan: daun pintu staf sebidang dengan kusen hitam di belakangnya (z-fighting,
   pintu tampak hitam). Daun pintu dimajukan 2 mm sehingga kusen menjadi bingkai.
1. Bevel hidup pada daun meja granit, dinding booth, pintu kayu, dan kayu lapis
2. Pintu staf: rozet dan gagang tuas stainless, pelat tendang, papan akrilik
   "KHUSUS KARYAWAN" dengan huruf timbul
3. Instalasi listrik tempel: sakelar, stopkontak ganda, pipa PVC ke plafon dengan klem
"""

import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

import bk_detail as D
import bk_mesh as BM
import bk_util as U

PREFIX = "KD"

BEVEL = {
    "black_counter_top": 0.006,
    "stall_wall": 0.008,
    "wood_door": 0.004,
    "kayu_lapis": 0.004,
    "kayu_gelap": 0.004,
}

BACK_FACE_Z = -6.5 + 0.14            # muka dinding belakang booth
DOOR_SHIFT = 0.002
DOOR_FACE_Z = -6.5 + 0.16 + 0.02 + DOOR_SHIFT   # muka depan daun pintu staf
# (booth, pusat pintu, sisi gagang -1 kiri / +1 kanan, x sakelar, pelat tendang?)
DOORS = (
    ("exsoe", -9.0 + 3.7 / 2 + 0.45, -1, -7.45, False),   # ada rak di depan kaki pintu
    ("waras", -5.3 + 3.7 / 2 - 0.3, -1, -4.45, True),
    ("kedai", -1.6 + 3.6 / 2 + 0.45, -1, -0.15, True),
)


def fix_door_leaves(imp):
    n = 0
    for ob in imp.objects:
        if ob.type == "MESH" and ob.data.materials and ob.data.materials[0].name == f"{PREFIX}_mat_wood_door":
            ob.data.transform(Matrix.Translation((0.0, -DOOR_SHIFT, 0.0)))   # +z Three = -Y Blender
            n += 1
    U.log(f"daun pintu dimajukan {DOOR_SHIFT * 1000:.0f} mm: {n} objek")


def apply_bevels(imp):
    n = 0
    for ob in imp.objects:
        if ob.type != "MESH" or not ob.data.materials:
            continue
        base = ob.data.materials[0].name[len(PREFIX) + 5:]
        if base in BEVEL:
            U.add_bevel(ob, width=BEVEL[base])
            n += 1
    U.log(f"bevel pada {n} objek")


def hardware(imp, spec):
    booths = {b["id"]: b for b in spec["stalls"]["booths"]}
    ss = U.find_material(PREFIX, "stainless")
    pvc = U.find_material(PREFIX, "pvc")
    dark = U.find_material(PREFIX, "steel_dark")
    acr = D.new_material(f"{PREFIX}_mat_akrilik_putih", "#f4f4f0", 0.25)
    ink = D.new_material(f"{PREFIX}_mat_tulisan_merah", "#b3261e", 0.4)
    objs = []
    for bid, dx0, hside, sx, kick in DOORS:
        bo = booths[bid]
        cx = (bo["minX"] + bo["maxX"]) / 2
        dx = cx + (0.45 if bid != "waras" else -0.3)
        assert abs(dx - dx0) < 1e-6, (bid, dx, dx0)
        b = BM.MeshBuilder(f"{PREFIX}_{bid}_perangkat", tile={})
        z = DOOR_FACE_Z
        hx = dx + hside * 0.33
        b.box(0.045, 0.16, 0.012, ss.name, pos=(hx, 1.0, z + 0.0065), bevel=0.004)          # rozet
        b.cylinder(0.009, 0.009, 0.035, ss.name, seg=10, pos=(hx, 1.04, z + 0.02), rot=(math.pi / 2, 0, 0))
        b.box(0.11, 0.018, 0.02, ss.name, pos=(hx - hside * 0.045, 1.04, z + 0.038), bevel=0.006)  # tuas
        b.cylinder(0.011, 0.011, 0.008, dark.name, seg=12, pos=(hx, 0.94, z + 0.012), rot=(math.pi / 2, 0, 0))
        if kick:
            b.box(0.8, 0.2, 0.0015, ss.name, pos=(dx, 0.12, z + 0.001))
        # papan akrilik di atas gagang
        b.box(0.3, 0.07, 0.004, acr.name, pos=(dx, 1.62, z + 0.002), bevel=0.0015)

        # sakelar + stopkontak ganda + pipa PVC ke plafon (dinding 3,1 m)
        zf = BACK_FACE_Z
        b.box(0.085, 0.085, 0.012, pvc.name, pos=(sx, 1.42, zf + 0.0065), bevel=0.003)
        b.box(0.03, 0.045, 0.006, pvc.name, pos=(sx, 1.42, zf + 0.0145), bevel=0.002)
        b.box(0.085, 0.145, 0.012, pvc.name, pos=(sx, 1.25, zf + 0.0065), bevel=0.003)
        for y in (1.215, 1.285):
            b.cylinder(0.02, 0.02, 0.005, dark.name, seg=16, pos=(sx, y, zf + 0.0145), rot=(math.pi / 2, 0, 0))
        b.cylinder(0.01, 0.01, 3.1 - 1.4625, pvc.name, seg=8, pos=(sx, (3.1 + 1.4625) / 2, zf + 0.011))
        for y in (1.9, 2.5, 3.0):
            b.box(0.03, 0.02, 0.025, pvc.name, pos=(sx, y, zf + 0.0125))
        ob = U.detail_object(imp, b, f"{PREFIX}_kedai_{bid}_perangkat", f"kedai_{bid}",
                             {m.name: m for m in (ss, pvc, dark, acr)})
        objs.append(ob)

        me = D.text_mesh("KHUSUS KARYAWAN", 0.034, f"{PREFIX}_{bid}_tulisan", ink, depth=0.0015)
        me.transform(Matrix.Translation(U.t2b(np.array([[dx, 1.62, z + 0.0045]]))[0]))
        me.name = f"{PREFIX}_kedai_{bid}_tulisan_pintu"
        t = bpy.data.objects.new(me.name, me)
        imp.link(t, f"kedai_{bid}")
        t["bk_label"] = f"kedai_{bid}"
        t["detail_blender"] = True
        objs.append(t)
    return objs


def collision_report(imp, details):
    """Hitung tumpang tindih tiap objek detail dengan geometri prosedural."""
    dg = bpy.context.evaluated_depsgraph_get()

    def tree(obs):
        bm = bmesh.new()
        for o in obs:
            me = o.evaluated_get(dg).to_mesh()
            me.transform(o.matrix_world)
            bm.from_mesh(me)
            o.evaluated_get(dg).to_mesh_clear()
        t = BVHTree.FromBMesh(bm)
        bm.free()
        return t

    base = tree([o for o in imp.objects if o.type == "MESH" and o not in details])
    for d in details:
        U.log(f"tabrakan {d.name}: {len(base.overlap(tree([d])))}")


def apply(imp, spec):
    fix_door_leaves(imp)
    apply_bevels(imp)
    det = hardware(imp, spec)
    collision_report(imp, det)
