"""Bangun ulang seluruh paket 4 (MP_) dari nol, simpan .blend, ekspor .glb.

Jalankan dari mana saja:
    "D:/Blender/blender.exe" -b --factory-startup --python blender/scripts/mebel/build_mebel.py

Opsi (setelah "--"):
    --no-export   hanya simpan .blend
"""

import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import mp_assets as A  # noqa: E402
import mp_cat  # noqa: E402
from mp_materials import build_materials  # noqa: E402
from mp_util import (REPO, get_collection, load_spec, make_empty, place,  # noqa: E402
                     reset_scene, tri_count, M3)
from mathutils import Vector  # noqa: E402

BLEND_PATH = os.path.join(REPO, "blender", "mebel-properti.blend")
GLB_PATH = os.path.join(REPO, "praktikum-threejs-06", "public", "models", "mebel-properti.glb")

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def rot_y_offset(base, offset, rot_y):
    """Posisi dunia (Three) dari offset lokal yang ikut diputar rotY."""
    ox, oy, oz = offset
    c, s = math.cos(rot_y), math.sin(rot_y)
    return (base[0] + ox * c + oz * s, base[1] + oy, base[2] - ox * s + oz * c)


def build():
    reset_scene()
    spec = load_spec()
    fur, props = spec["furniture"], spec["props"]
    mats = build_materials()
    col = get_collection("MP_mebel_properti")
    report = []  # (nama, pos_three, rotY, rotX, catatan)

    def put(name, mesh, pos, rot_y=0.0, rot_x=0.0, parent=None, note="", props_=None):
        ob = place(name, mesh, col, pos, rot_y=rot_y, rot_x=rot_x, parent=parent, props=props_)
        report.append((name, pos, rot_y, rot_x, note))
        return ob

    # 1. Meja kantin --------------------------------------------------------
    g = make_empty("MP_grup_meja_kantin", col)
    canteen = fur["canteenBenchTables"]
    me = A.build_canteen_table(canteen[0], mats)
    for i, t in enumerate(canteen):
        put(f"MP_meja_kantin_{i + 1:02d}", me, (t["x"], 0.0, t["z"]), parent=g,
            note=f"canteenBenchTables[{i}]", props_={"spec_index": i})

    # 2. Meja lesehan -------------------------------------------------------
    g = make_empty("MP_grup_meja_lesehan", col)
    les = fur["lesehanTables"]
    mesh_var = {v: A.build_lesehan_table(les[0]["w"], les[0]["d"], mats, v) for v in "AB"}
    for i, t in enumerate(les):
        var = "A" if i % 2 == 0 else "B"
        y, rx = 0.0, 0.0
        if t.get("tilted"):
            # Sudut sama dengan furniture.js. Angkat dihitung dari titik terendah
            # mesh sebenarnya: rumus kode asli hanya memeriksa tepi atas daun meja,
            # sehingga tepi bawah papan tembus lantai 4,6 mm.
            rx, _lift_kode = A.lesehan_tilt(t["d"])
            y = A.tilt_lift_from_mesh(mesh_var[var], rx)
        put(f"MP_meja_lesehan_{i + 1:02d}", mesh_var[var], (t["x"], y, t["z"]),
            rot_y=t.get("rotY", 0.0), rot_x=rx, parent=g,
            note=f"lesehanTables[{i}] varian {var}" + (" MIRING" if t.get("tilted") else ""),
            props_={"spec_index": i, "varian": var, "tilted": bool(t.get("tilted"))})

    # 3. Printing station + lemari display ----------------------------------
    g = make_empty("MP_grup_printing", col)
    ps = props["printingStation"]
    put("MP_printing_station", A.build_printing_station(mats), (ps["x"], 0.0, ps["z"]),
        rot_y=ps.get("rotY", 0.0), parent=g, note="printingStation")
    cab = props["wallDisplayCabinet"]
    put("MP_lemari_display_dinding", A.build_display_cabinet(cab, mats),
        (cab["x"], cab["y"], cab["z"]), parent=g, note="wallDisplayCabinet")

    # 4. Papan ---------------------------------------------------------------
    g = make_empty("MP_grup_papan", col)
    bs = props["blueRuleSign"]
    put("MP_papan_biru_dilarang_makan", A.build_blue_sign(mats), (bs["x"], 0.0, bs["z"]),
        rot_y=bs.get("rotY", 0.0), parent=g, note="blueRuleSign")
    ph = props["perhatianSigns"]
    s0, s1 = ph[0], ph[1]
    p0 = (s0["x"], s0["y"], s0["z"])
    # Papan #1 dilengkungkan mengikuti drum tangga (building.js); pusatnya tetap di spec.
    r0 = A.drum_radius_at(p0)
    cek = {"cek_posisi": "dinding drum tangga paket WB_ (building.js r 1,68)"}
    put("MP_papan_perhatian_01_tangga", A.build_perhatian_double(mats, bend_r=r0), p0,
        rot_y=s0["rotY"], parent=g, note=f"perhatianSigns[0] lengkung r={r0:.3f} (cek bersama Sandy)",
        props_=cek)
    # Alarm: sudut tangensial sama dengan props.js, tetapi ditempel di permukaan drum
    pos, ry = A.drum_mount(p0, s0["rotY"], A.ALARM_BEL_OFFSET)
    put("MP_alarm_bel_dekat_perhatian_01", A.build_alarm_bell(mats), pos, rot_y=ry, parent=g,
        note="bel alarm, menempel drum", props_=cek)
    pos, ry = A.drum_mount(p0, s0["rotY"], A.ALARM_CALLPOINT_OFFSET)
    put("MP_alarm_callpoint_dekat_perhatian_01", A.build_alarm_callpoint(mats), pos, rot_y=ry,
        parent=g, note="call point, menempel drum", props_=cek)
    put("MP_papan_perhatian_02_printing", A.build_perhatian_single(mats),
        (s1["x"], s1["y"], s1["z"]), rot_y=s1["rotY"], parent=g, note="perhatianSigns[1]")

    # 5. Tanaman -------------------------------------------------------------
    g = make_empty("MP_grup_tanaman", col)
    plant_mesh = {"medium": A.build_plant_medium(mats), "tall": A.build_plant_tall(mats)}
    counter = {"medium": 0, "tall": 0}
    for i, p in enumerate(props["pottedPlants"]):
        counter[p["size"]] += 1
        put(f"MP_tanaman_{p['size']}_{counter[p['size']]:02d}", plant_mesh[p["size"]],
            (p["x"], 0.0, p["z"]), parent=g, note=f"pottedPlants[{i}] {p['size']}")

    # 6. Aksesori meja ---------------------------------------------------------
    g = make_empty("MP_grup_aksesori", col)
    acc_mesh = {"laptop-study": A.build_laptop_set(mats), "bottles": A.build_bottle_set(mats)}
    acc_name = {"laptop-study": "MP_laptop_set", "bottles": "MP_botol_set"}
    counter = {}
    top_y = A.LESEHAN["height"]
    for acc in props["tableAccessories"]:
        t = les[acc["tableIndex"]]
        if t.get("tilted"):
            continue
        counter[acc["type"]] = counter.get(acc["type"], 0) + 1
        put(f"{acc_name[acc['type']]}_{counter[acc['type']]:02d}", acc_mesh[acc["type"]],
            (t["x"], top_y, t["z"]), rot_y=t.get("rotY", 0.0), parent=g,
            note=f"di lesehanTables[{acc['tableIndex']}]",
            props_={"meja_index": acc["tableIndex"]})

    # 7. Kucing ----------------------------------------------------------------
    c = props["cat"]
    body_me, head_me = mp_cat.build_cat(mats)
    body = put("MP_kucing", body_me, (c["x"], 0.0, c["z"]), rot_y=c.get("rotY", 0.0),
               note="cat (badan + ekor)")
    head = bpy.data.objects.new("MP_kucing_kepala", head_me)
    col.objects.link(head)
    head.parent = body
    head.location = M3 @ mp_cat.NECK  # pivot leher, ruang lokal badan
    report.append(("MP_kucing_kepala", tuple(mp_cat.NECK), 0.0, 0.0, "anak MP_kucing, pivot leher (lokal)"))

    return report


def print_report(report):
    bpy.context.view_layer.update()
    print("\n[MP] TABEL POSISI (Three -> Blender)")
    hdr = f"{'objek':40s} {'Three (x, y, z)':>26s} {'rotY':>7s} {'rotX':>7s}   {'Blender world (X, Y, Z)':>26s} {'rotZ':>7s}  cek  catatan"
    print(hdr)
    bad = 0
    for name, pos, ry, rx, note in report:
        ob = bpy.data.objects[name]
        w = ob.matrix_world.to_translation()
        e = ob.matrix_world.to_euler("XYZ")
        local = name == "MP_kucing_kepala"
        if local:
            ok = True
        else:
            exp = Vector((pos[0], -pos[2], pos[1]))
            ok = (w - exp).length < 1e-5 and abs(e.z - ry) < 1e-5 and abs(e.x - rx) < 1e-5
        bad += not ok
        print(f"{name:40s} ({pos[0]:7.3f},{pos[1]:7.3f},{pos[2]:7.3f}) {ry:7.3f} {rx:7.3f}   "
              f"({w.x:7.3f},{w.y:7.3f},{w.z:7.3f}) {e.z:7.3f}  {'OK ' if ok else 'XX '}  {note}")
    print(f"[MP] objek tidak cocok: {bad}")


def print_tris():
    print("\n[MP] SEGITIGA")
    total = 0
    seen = {}
    for ob in bpy.data.objects:
        if ob.type != "MESH":
            continue
        n = tri_count(ob.data)
        total += n
        seen.setdefault(ob.data.name, [n, 0])[1] += 1
    for name, (n, k) in sorted(seen.items()):
        print(f"  {name:36s} {n:7d} x {k:2d} = {n * k:7d}")
    print(f"  {'TOTAL (dirender)':36s} {total:7d}")


def export_glb():
    os.makedirs(os.path.dirname(GLB_PATH), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=GLB_PATH,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_extras=True,
        export_draco_mesh_compression_enable=False,
        export_animations=False,
        export_cameras=False,
        export_lights=False,
    )
    print(f"[MP] GLB: {GLB_PATH} ({os.path.getsize(GLB_PATH) / 1024:.0f} KB)")


if __name__ == "__main__":
    rep = build()
    print_report(rep)
    print_tris()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH, compress=True)
    print(f"[MP] BLEND: {BLEND_PATH}")
    if "--no-export" not in ARGS:
        export_glb()
