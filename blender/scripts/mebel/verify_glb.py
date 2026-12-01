"""Periksa mebel-properti.glb terhadap layoutSpec.js (koordinat Three, Y atas).

    "D:/Blender/blender.exe" -b --factory-startup --python blender/scripts/mebel/verify_glb.py

Mencetak posisi/rotY tiap node MP_ dari file GLB (tanpa Blender), jumlah
mesh unik vs node (cek linked duplicate), alphaMode material, dan segitiga.
"""

import json
import math
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mp_util import REPO, load_spec  # noqa: E402

GLB = os.path.join(REPO, "praktikum-threejs-06", "public", "models", "mebel-properti.glb")


def read_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    magic, ver, _ = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF" and ver == 2
    ln, typ = struct.unpack_from("<I4s", data, 12)
    assert typ == b"JSON"
    return json.loads(data[20:20 + ln])


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz)


def qrot(q, v):
    x, y, z, w = qmul(qmul(q, (*v, 0.0)), (-q[0], -q[1], -q[2], q[3]))
    return (x, y, z)


def world_nodes(g):
    nodes = g["nodes"]
    out = {}

    def walk(i, pt, pq):
        n = nodes[i]
        t = n.get("translation", [0, 0, 0])
        q = n.get("rotation", [0, 0, 0, 1])
        rt = qrot(pq, t)
        wt = (pt[0] + rt[0], pt[1] + rt[1], pt[2] + rt[2])
        wq = qmul(pq, q)
        out[n.get("name", str(i))] = (wt, wq, n)
        for c in n.get("children", []):
            walk(c, wt, wq)

    for r in g["scenes"][g.get("scene", 0)]["nodes"]:
        walk(r, (0, 0, 0), (0, 0, 0, 1))
    return out


def euler_from_q(q):
    """rotY (yaw) dan kemiringan dari kuaternion (urutan Three Ry*Rx)."""
    x, y, z, w = q
    # matriks rotasi
    m00 = 1 - 2 * (y * y + z * z)
    m20 = 2 * (x * z - y * w)
    m12 = 2 * (y * z - x * w)
    m11 = 1 - 2 * (x * x + z * z)
    rot_y = math.atan2(-m20, m00)
    rot_x = math.atan2(-m12, m11)
    return rot_y, rot_x


def expected(spec):
    f, p = spec["furniture"], spec["props"]
    e = {}
    for i, t in enumerate(f["canteenBenchTables"]):
        e[f"MP_meja_kantin_{i + 1:02d}"] = (t["x"], 0.0, t["z"], 0.0)
    for i, t in enumerate(f["lesehanTables"]):
        e[f"MP_meja_lesehan_{i + 1:02d}"] = (t["x"], None, t["z"], t.get("rotY", 0.0))
    ps = p["printingStation"]
    e["MP_printing_station"] = (ps["x"], 0.0, ps["z"], ps.get("rotY", 0.0))
    c = p["wallDisplayCabinet"]
    e["MP_lemari_display_dinding"] = (c["x"], c["y"], c["z"], 0.0)
    b = p["blueRuleSign"]
    e["MP_papan_biru_dilarang_makan"] = (b["x"], 0.0, b["z"], b.get("rotY", 0.0))
    s = p["perhatianSigns"]
    e["MP_papan_perhatian_01_tangga"] = (s[0]["x"], s[0]["y"], s[0]["z"], s[0]["rotY"])
    e["MP_papan_perhatian_02_printing"] = (s[1]["x"], s[1]["y"], s[1]["z"], s[1]["rotY"])
    cnt = {"medium": 0, "tall": 0}
    for pp in p["pottedPlants"]:
        cnt[pp["size"]] += 1
        e[f"MP_tanaman_{pp['size']}_{cnt[pp['size']]:02d}"] = (pp["x"], 0.0, pp["z"], 0.0)
    les = f["lesehanTables"]
    cnt = {}
    names = {"laptop-study": "MP_laptop_set", "bottles": "MP_botol_set"}
    for a in p["tableAccessories"]:
        t = les[a["tableIndex"]]
        cnt[a["type"]] = cnt.get(a["type"], 0) + 1
        e[f"{names[a['type']]}_{cnt[a['type']]:02d}"] = (t["x"], 0.34, t["z"], t.get("rotY", 0.0))
    e["MP_kucing"] = (p["cat"]["x"], 0.0, p["cat"]["z"], p["cat"].get("rotY", 0.0))
    return e


def main():
    g = read_glb(GLB)
    spec = load_spec()
    wn = world_nodes(g)
    exp = expected(spec)
    print(f"\n[VERIFY] {GLB}")
    print(f"{'node':38s} {'GLB (x, y, z)':>27s} {'rotY':>7s}   {'spec (x, y, z)':>27s} {'rotY':>7s}  hasil")
    bad = 0
    for name, (ex, ey, ez, ery) in exp.items():
        if name not in wn:
            print(f"{name:38s} TIDAK ADA DI GLB")
            bad += 1
            continue
        (x, y, z), q, _ = wn[name]
        ry, rx = euler_from_q(q)
        ok = abs(x - ex) < 1e-4 and abs(z - ez) < 1e-4 and abs(ry - ery) < 1e-4
        if abs(rx) > 1e-4:
            print(f"  {name}: miring rotX = {rx:.4f} rad ({math.degrees(rx):.1f} deg)")
        if ey is not None:
            ok = ok and abs(y - ey) < 1e-4
        bad += not ok
        eys = f"{ey:7.3f}" if ey is not None else "    ---"
        print(f"{name:38s} ({x:7.3f},{y:7.3f},{z:7.3f}) {ry:7.3f}   ({ex:7.3f},{eys},{ez:7.3f}) {ery:7.3f}  {'OK' if ok else 'BEDA'}")
    print(f"[VERIFY] node tidak cocok: {bad}")

    # linked duplicate: banyak node menunjuk mesh yang sama
    use = {}
    for n in g["nodes"]:
        if "mesh" in n:
            use.setdefault(g["meshes"][n["mesh"]]["name"], []).append(n["name"])
    print(f"\n[VERIFY] mesh unik: {len(g['meshes'])}, node bermesh: {sum(len(v) for v in use.values())}")
    for m, ns in use.items():
        if len(ns) > 1:
            print(f"  {m}: {len(ns)} node")

    tris = 0
    for n in g["nodes"]:
        if "mesh" not in n:
            continue
        for pr in g["meshes"][n["mesh"]]["primitives"]:
            tris += g["accessors"][pr["indices"]]["count"] // 3
    print(f"[VERIFY] segitiga dirender: {tris}")

    print("[VERIFY] material:")
    for m in g["materials"]:
        print(f"  {m['name']:32s} alpha={m.get('alphaMode', 'OPAQUE'):6s} "
              f"tekstur={'ya' if 'baseColorTexture' in m.get('pbrMetallicRoughness', {}) else '-'}")
    if "extensionsUsed" in g:
        print(f"[VERIFY] extensionsUsed: {g['extensionsUsed']}")


main()
