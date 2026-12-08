"""Pemeriksaan akhir paket 4 (jalankan pada mebel-properti.blend).

    "D:/Blender/blender.exe" -b blender/mebel-properti.blend --python blender/scripts/mebel/final_check.py

Mencetak:
  - per mesh: segitiga, tepi non-manifold (>2 wajah), tepi terbuka, wajah luas nol,
    komponen tertutup bernormal terbalik (volume bertanda negatif)
  - per objek: skala (harus 1), bounding box dunia (koordinat Three) dan pembanding spec
  - material dan tekstur (ukuran, format)
"""

import os
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mp_util import load_spec  # noqa: E402


def mesh_stats(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()
    nonman = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    boundary = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    zero = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
    # komponen terhubung: hitung volume bertanda untuk yang tertutup
    seen, inverted, closed = set(), 0, 0
    for f0 in bm.faces:
        if f0.index in seen:
            continue
        stack, comp = [f0], []
        seen.add(f0.index)
        while stack:
            f = stack.pop()
            comp.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen:
                        seen.add(g.index)
                        stack.append(g)
        edges = {e for f in comp for e in f.edges}
        if all(len(e.link_faces) == 2 for e in edges):
            closed += 1
            vol = 0.0
            for f in comp:
                vs = [v.co for v in f.verts]
                for i in range(1, len(vs) - 1):
                    vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
            if vol < 0:
                inverted += 1
    tris = sum(len(f.verts) - 2 for f in bm.faces)
    bm.free()
    return tris, nonman, boundary, zero, closed, inverted


def world_bbox_three(ob):
    pts = [ob.matrix_world @ v.co for v in ob.data.vertices]
    xs = [p.x for p in pts]
    ys = [p.z for p in pts]          # Three y = Blender Z
    zs = [-p.y for p in pts]         # Three z = -Blender Y
    return (min(xs), max(xs)), (min(ys), max(ys)), (min(zs), max(zs))


def spec_ref(spec):
    f, p = spec["furniture"], spec["props"]
    ref = {}
    for i, t in enumerate(f["canteenBenchTables"]):
        ref[f"MP_meja_kantin_{i + 1:02d}"] = f"x {t['x']} z {t['z']} | daun {t['length']} x {t['width']}, tinggi {t['height']}"
    for i, t in enumerate(f["lesehanTables"]):
        ref[f"MP_meja_lesehan_{i + 1:02d}"] = (f"x {t['x']} z {t['z']} rotY {t['rotY']} | {t['w']} x {t['d']}, tinggi 0.34"
                                               + (" (MIRING)" if t["tilted"] else ""))
    ps = p["printingStation"]
    ref["MP_printing_station"] = f"x {ps['x']} z {ps['z']} | kode: 0.98 lebar, tinggi 1.98"
    c = p["wallDisplayCabinet"]
    ref["MP_lemari_display_dinding"] = f"x {c['x']} y {c['y']} z {c['z']} | {c['w']} x {c['h']} x {c['d']}"
    b = p["blueRuleSign"]
    ref["MP_papan_biru_dilarang_makan"] = f"x {b['x']} z {b['z']} rotY {b['rotY']} | kode: papan 0.92 x 0.72, tiang 1.1"
    s = p["perhatianSigns"]
    ref["MP_papan_perhatian_01_tangga"] = f"x {s[0]['x']} y {s[0]['y']} z {s[0]['z']} | 2 x (1.15 x 0.72)"
    ref["MP_papan_perhatian_02_printing"] = f"x {s[1]['x']} y {s[1]['y']} z {s[1]['z']} | 1.05 x 0.68"
    cnt = {"medium": 0, "tall": 0}
    for pp in p["pottedPlants"]:
        cnt[pp["size"]] += 1
        ref[f"MP_tanaman_{pp['size']}_{cnt[pp['size']]:02d}"] = f"x {pp['x']} z {pp['z']} | {pp['size']}"
    ref["MP_kucing"] = f"x {p['cat']['x']} z {p['cat']['z']} rotY {p['cat']['rotY']}"
    return ref


def main():
    spec = load_spec()
    print("\n[FINAL] MESH")
    print(f"{'mesh':34s} {'tris':>6s} {'user':>4s} {'nonman':>6s} {'terbuka':>7s} {'luas0':>5s} {'tutup':>5s} {'terbalik':>8s}")
    total = 0
    for me in sorted(bpy.data.meshes, key=lambda m: m.name):
        if me.users == 0:
            continue
        t, nm, bd, z, cl, inv = mesh_stats(me)
        total += t * me.users
        print(f"{me.name:34s} {t:6d} {me.users:4d} {nm:6d} {bd:7d} {z:5d} {cl:5d} {inv:8d}")
    print(f"[FINAL] total segitiga dirender: {total}")

    print("\n[FINAL] OBJEK (bbox dunia, koordinat Three: x, y, z)")
    ref = spec_ref(spec)
    for ob in sorted(bpy.data.objects, key=lambda o: o.name):
        if ob.type != "MESH":
            continue
        sc = tuple(round(v, 6) for v in ob.scale)
        (x0, x1), (y0, y1), (z0, z1) = world_bbox_three(ob)
        print(f"{ob.name:40s} skala {'OK' if sc == (1, 1, 1) else sc} "
              f"x[{x0:7.3f},{x1:7.3f}] y[{y0:6.3f},{y1:6.3f}] z[{z0:7.3f},{z1:7.3f}] "
              f"ukuran {x1 - x0:5.3f} x {y1 - y0:5.3f} x {z1 - z0:5.3f} || {ref.get(ob.name, '')}")

    print("\n[FINAL] MATERIAL -> TEKSTUR")
    for m in sorted(bpy.data.materials, key=lambda m: m.name):
        if m.users == 0 or not m.name.startswith("MP_"):
            continue
        imgs = [n.image for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image]
        desc = ", ".join(f"{i.name} {i.size[0]}x{i.size[1]} {i.file_format}" for i in imgs) or "-"
        print(f"  {m.name:30s} {desc}")
    big = [i for i in bpy.data.images if max(i.size) > 2048]
    print(f"[FINAL] tekstur > 2048 px: {len(big)}")
    unused = [m.name for m in bpy.data.materials if m.users == 0]
    print(f"[FINAL] material tak terpakai: {unused}")


main()
