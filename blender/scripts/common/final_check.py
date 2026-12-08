"""Pemeriksaan akhir satu paket (jalankan pada .blend hasil build).

    "D:/Blender/blender.exe" -b blender/wing-b.blend --python blender/scripts/common/final_check.py

Prefix paket dibaca dari koleksi akar (WA, WB, KD). Dicetak:
  - penamaan: setiap objek, mesh, material, dan koleksi berawalan prefix paket
  - transform: skala objek statis harus 1 (node dinamis boleh membawa skala Three)
  - per mesh setelah modifier: segitiga, tepi non-manifold (>2 muka), muka luas nol
  - total segitiga paket vs batas 100.000
  - material transparan (alpha BLEND) wajib mengandung kata "glass" kecuali stiker/noda
    yang transparansinya datang dari tekstur
  - gambar: semua di-pack, tidak ada yang > 2048 px; material tak terpakai
Keluar dengan kode 1 bila ada pelanggaran wajib.
"""

import sys

import bmesh
import bpy

LIMIT = 100_000


def root_prefix():
    for c in bpy.data.collections:
        if c.name in ("WA", "WB", "KD", "MP"):
            return c.name
    names = [o.name.split("_")[0] for o in bpy.data.objects]
    return max(set(names), key=names.count)


def eval_stats(ob, dg):
    me = ob.evaluated_get(dg).to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    nonman = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    zero = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
    tris = sum(len(f.verts) - 2 for f in bm.faces)
    bm.free()
    ob.evaluated_get(dg).to_mesh_clear()
    return tris, nonman, zero


def texture_alpha(mat):
    """True bila input Alpha BSDF tersambung ke tekstur (stiker, noda, daun)."""
    bsdf = mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree else None
    return bool(bsdf and bsdf.inputs["Alpha"].links)


def main():
    P = root_prefix()
    errors, warns = [], []
    dg = bpy.context.evaluated_depsgraph_get()

    bad = [o.name for o in bpy.data.objects if not o.name.startswith(P + "_")]
    bad += [m.name for m in bpy.data.meshes if m.users and not m.name.startswith(P + "_")]
    bad += [m.name for m in bpy.data.materials if m.users and not m.name.startswith(P + "_")]
    bad += [c.name for c in bpy.data.collections if c.name != P and not c.name.startswith(P + "_")]
    if bad:
        errors.append(f"nama tanpa prefix {P}_: {bad[:10]}")

    total = nonman_total = zero_total = 0
    rows = []
    for ob in sorted(bpy.data.objects, key=lambda o: o.name):
        if ob.type != "MESH":
            continue
        if not ob.get("dynamic") and not ob.parent and tuple(round(v, 6) for v in ob.scale) != (1, 1, 1):
            errors.append(f"skala bukan 1: {ob.name} {tuple(ob.scale)}")
        t, nm, z = eval_stats(ob, dg)
        total += t
        nonman_total += nm
        zero_total += z
        rows.append((t, ob.name, nm, z))
    print(f"\n[FINAL] paket {P}: {len(rows)} objek mesh")
    print(f"{'objek (10 terberat)':44s} {'tris':>7s} {'nonman':>6s} {'luas0':>5s}")
    for t, n, nm, z in sorted(rows, reverse=True)[:10]:
        print(f"  {n:42s} {t:7d} {nm:6d} {z:5d}")
    print(f"[FINAL] total segitiga {total} (batas {LIMIT}) | tepi non-manifold {nonman_total} | muka luas nol {zero_total}")
    if total > LIMIT:
        errors.append(f"segitiga {total} > {LIMIT}")
    if zero_total:
        warns.append(f"{zero_total} muka luas nol")

    used = [m for m in bpy.data.materials if m.users]
    for m in used:
        if m.surface_render_method == "BLENDED" and "glass" not in m.name and not texture_alpha(m):
            errors.append(f"material transparan tanpa kata glass: {m.name}")
    glass = [m.name for m in used if "glass" in m.name]
    print(f"[FINAL] material: {len(used)} terpakai, kaca: {glass}")

    imgs = [i for i in bpy.data.images if i.users and i.type == "IMAGE"]
    unpacked = [i.name for i in imgs if not i.packed_file]
    big = [i.name for i in imgs if max(i.size) > 2048]
    print(f"[FINAL] gambar: {len(imgs)}, belum di-pack {unpacked}, > 2048 px {big}")
    if unpacked:
        errors.append(f"gambar belum di-pack: {unpacked}")
    if big:
        errors.append(f"gambar > 2048 px: {big}")
    unused = [m.name for m in bpy.data.materials if m.users == 0]
    if unused:
        warns.append(f"material tak terpakai: {unused}")

    dyn = [o.name for o in bpy.data.objects if o.get("dynamic")]
    print(f"[FINAL] node dinamis: {dyn}")
    for w in warns:
        print(f"[FINAL] PERINGATAN {w}")
    for e in errors:
        print(f"[FINAL] GAGAL {e}")
    print("[FINAL] LULUS" if not errors else "[FINAL] ADA PELANGGARAN")
    return 0 if not errors else 1


sys.exit(main())
