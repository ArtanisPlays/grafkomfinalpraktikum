"""Detail Wing B yang dimodelkan langsung di Blender (di atas geometri prosedural).

Angka dalam ruang Three (Y atas, Z selatan), diambil dari layoutSpec.js, building.js
(buildSteelWingStructure, buildStaircase) dan details.js (RoofTrim) supaya menempel tepat.

1. Bevel hidup pada plester, balok jingga, plint, keramik tangga, kayu, dan laminasi
2. Lembaran seng gelombang sungguhan di tiga bidang atap paviliun (rusuk 19 cm)
   - bidang barat berhenti 0,3 m sebelum bubungan supaya tidak menembus tutup bubungan
3. Gagang, engsel, dan kunci pintu gudang bawah tangga
4. Braket dinding pegangan tangga dan tutup ujung pegangan
5. Sakelar lampu dan stopkontak di dinding gudang bawah tangga
"""

import math

import bmesh
import bpy

import bk_detail as D
import bk_mesh as BM
import bk_util as U

PREFIX = "WB"

BEVEL = {
    "plester_putih": 0.012,
    "balok_oranye": 0.01,
    "beton_plint": 0.015,
    "keramik_tangga": 0.004,
    "laminasi_putih": 0.004,
    "kayu_gelap": 0.004,
    "kayu_bangku": 0.004,
    "kabinet_putih": 0.004,
}
NO_BEVEL_LABELS = {"kolom", "lampu"}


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


def roof_y(x, z):
    """getSteelWingRoofY di building.js (plafon/kayu; seng +0,22)."""
    if x >= 15.5:
        return 6.4 + (x - 15.5) / 6.0 * (4.85 - 6.4)
    west = 4.85 + max(0.0, (z + 14.2) / 7.7) * (6.2 - 4.85) if z <= -6.5 else 6.2
    return 6.4 + (15.5 - x) / 4.0 * (west - 6.4)


def corrugated_roof(imp, spec):
    sw = spec["wings"]["steelWing"]
    rx, ry = sw["ridgeX"], sw["ridgeY"] + 0.22
    east_x = sw["maxX"] + 0.35
    z0, z1 = sw["minZ"] - 0.25, sw["maxZ"] + 0.25
    y_east = roof_y(east_x, -10) + 0.22
    west_stop = rx - 0.3

    def west_y(z, x):
        # garis tengah pelat seng barat (createSlopedSlabX / createThickQuadSlab)
        ye = 6.42 if z >= -6.5 else 5.07
        return ye + (x - 11.5) / 4.0 * (ry - ye)

    src = U.find_material(PREFIX, "atap_seng")
    mat = D.copy_material(src, f"{PREFIX}_mat_atap_seng_gelombang", strip_normal=True, double=True)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    cols = 0
    # timur: bubungan -> talang timur, profil gelombang mengikuti Z
    cols += D.corrugated_patch(bm, uvl, ((rx, ry, z0), (rx, ry, z1), (east_x, y_east, z1), (east_x, y_east, z0)),
                               rib_axis=2)
    # barat selatan (z -6,5..3,75): datar ke arah Z
    cols += D.corrugated_patch(bm, uvl, ((west_stop, west_y(0, west_stop), -6.5), (west_stop, west_y(0, west_stop), z1),
                                         (11.5, 6.42, z1), (11.5, 6.42, -6.5)), rib_axis=2)
    # barat utara (z -14,75..-6,5): bidang terpuntir, ikuti bilinear dengan banyak baris
    cols += D.corrugated_patch(bm, uvl, ((west_stop, west_y(-10, west_stop), z0),
                                         (west_stop, west_y(-10, west_stop), -6.5),
                                         (11.5, 6.42, -6.5), (11.5, 5.07, z0)),
                               rib_axis=2, rows=14, lift=0.05)
    me = D.finish_mesh(bm, f"{PREFIX}_atap_seng_gelombang", mat)
    ob = bpy.data.objects.new(f"{PREFIX}_paviliun_seng_gelombang", me)
    imp.link(ob, "paviliun")
    ob["bk_label"] = "paviliun"
    ob["detail_blender"] = True
    n = D.remove_top_faces([o for o in imp.objects if o.get("bk_label") == "paviliun"], src, 4.0)
    U.log(f"seng gelombang paviliun: {cols} kolom, {n} muka atas lama dihapus")


def hardware(imp, spec):
    ss = U.find_material(PREFIX, "stainless")
    dark = U.find_material(PREFIX, "steel_dark")
    pvc = U.find_material(PREFIX, "pvc")
    rail = U.find_material(PREFIX, "pegangan_biru")
    mats = {m.name: m for m in (ss, dark, pvc, rail) if m}
    b = BM.MeshBuilder(f"{PREFIX}_perangkat", tile={})

    # Pintu gudang bawah tangga: daun 0,06 x 1,5 x 0,78 di x = 11,89 (muka barat 11,86),
    # z 0,26..1,04; engsel di sisi selatan, gagang di sisi utara.
    xf = 12.48 - 0.55 - 0.04 - 0.03
    b.box(0.012, 0.16, 0.045, ss.name, pos=(xf - 0.006, 0.82, 0.33), bevel=0.004)          # rozet
    b.cylinder(0.009, 0.009, 0.035, ss.name, seg=10, pos=(xf - 0.02, 0.86, 0.33), rot=(0, 0, math.pi / 2))
    b.box(0.02, 0.018, 0.11, ss.name, pos=(xf - 0.038, 0.86, 0.375), bevel=0.006)          # tuas
    b.cylinder(0.011, 0.011, 0.008, dark.name, seg=12, pos=(xf - 0.006, 0.76, 0.33), rot=(0, 0, math.pi / 2))
    for y in (0.22, 1.32):
        b.cylinder(0.008, 0.008, 0.09, ss.name, seg=8, pos=(xf - 0.008, y, 1.035))      # engsel

    # Sakelar dan stopkontak di dinding barat gudang (muka x = 11,99 - 0,1 = 11,86? pakai badan gudang)
    closet_w = 1.1 * 2 + 0.2
    xw = (13.78 + 12.48) / 2 - closet_w / 2 - 0.006
    for z, y, kind in ((-0.55, 1.35, "saklar"), (-0.4, 1.35, "saklar"), (-0.55, 0.32, "stop")):
        b.box(0.012, 0.085, 0.085, pvc.name, pos=(xw, y, z), bevel=0.003)
        if kind == "saklar":
            b.box(0.006, 0.045, 0.03, pvc.name, pos=(xw - 0.008, y, z), bevel=0.002)
        else:
            b.cylinder(0.022, 0.022, 0.006, dark.name, seg=16, pos=(xw - 0.007, y, z), rot=(0, 0, math.pi / 2))

    # Tutup ujung bulat pegangan tangga (ujung rel miring di z -3,6 dan 1,5)
    mid, top = 1.675, 3.35
    for bx, za, ya, zb, yb in ((13.78 + 0.55 + 0.075, -3.6, 0.0, 1.5, mid),
                               (12.48 - 0.55 - 0.075, -3.6, top, 1.5, mid),
                               ((13.78 + 12.48) / 2, -3.6, top, 1.5, mid)):
        ang = math.atan2(yb - ya, zb - za)
        L = math.hypot(zb - za, yb - ya) + 0.06
        cy, cz = (ya + yb) / 2, (za + zb) / 2
        for s in (-1, 1):
            # titik ujung rel (rel di y lokal 1,08 pada grup yang diputar -ang)
            ly, lz = 1.08, s * L / 2
            y = cy + ly * math.cos(ang) + lz * math.sin(ang)
            z = cz - ly * math.sin(ang) + lz * math.cos(ang)
            b.sphere(0.034, rail.name, seg=12, rings=8, pos=(bx, y, z))

    U.detail_object(imp, b, f"{PREFIX}_tangga_perangkat", "tangga_detail", mats)


def apply(imp, spec):
    apply_bevels(imp)
    corrugated_roof(imp, spec)
    hardware(imp, spec)
