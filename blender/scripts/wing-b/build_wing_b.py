"""Bangun ulang paket 2 (WB_, Wing B + tangga + mezanin) dari nol, simpan .blend, ekspor .glb.

    "D:/Blender/blender.exe" -b --factory-startup --python blender/scripts/wing-b/build_wing_b.py

Opsi setelah "--":
    --no-export   hanya simpan .blend
    --dump DIR    pakai hasil dump yang sudah ada (lewati Node)
"""

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "common"))
sys.path.insert(0, HERE)

import bk_util as U  # noqa: E402
import wb_detail  # noqa: E402

PREFIX = "WB"
BLEND_PATH = os.path.join(U.REPO, "blender", "wing-b.blend")
GLB_PATH = os.path.join(U.APP, "public", "models", "wing-b.glb")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []

# Tekstur dari kanvas prosedural (materials.js, details.js, steelWing.js) ikut di-pack;
# peta bump diubah menjadi normal map karena glTF tidak mengenal bump map.
TEXTURED = True


# Tekstur foto CC0 menggantikan kanvas prosedural (sumber: blender/tekstur/README.md)
TEXTURE_OVERRIDES = {
    "keramik_lantai": {
        "color": "blender/tekstur/lantai_keramik_putih/warna.jpg",
        "normal": "blender/tekstur/lantai_keramik_putih/normal_gl.jpg",
        "roughness": "blender/tekstur/lantai_keramik_putih/kekasaran.jpg",
        "metres": 2.0,             # 4 x 4 keramik 50 cm, nat di kelipatan 0,5 m seperti aslinya
        "env_map_intensity": 0.55,
    },
}


def dynamic_name(d):
    """Kepala kipas (berayun, rotation.y) dan baling-baling (berputar, rotation.z).
    Nomor kipas dipertahankan supaya fase ayunan (i * 1,9) di Three tetap sama."""
    m = re.match(r"WallFan_(\d+)_(head|rotor)$", d["name"])
    if m:
        part = "kepala" if m.group(2) == "head" else "baling"
        return f"{PREFIX}_kipas_{m.group(1)}_{part}"
    return f"{PREFIX}_{d['name']}"


def build():
    U.reset_scene()
    dump = ARGS[ARGS.index("--dump") + 1] if "--dump" in ARGS else U.run_dump([PREFIX])
    man = U.load_dump(dump)
    imp = U.Importer(man, PREFIX, textured=TEXTURED, overrides=TEXTURE_OVERRIDES)
    static, dynamic = imp.collect()
    imp.build_static(static)
    imp.build_dynamic(dynamic, dynamic_name)
    wb_detail.apply(imp, man["spec"])

    total = 0
    for col in sorted(imp.root.children, key=lambda c: c.name):
        tris = sum(U.tri_count_eval(o) for o in col.all_objects)
        total += tris
        print(f"  {col.name:32s} {len(col.all_objects):4d} objek {tris:7d} segitiga")
    print(f"  {'TOTAL':32s} {len(imp.objects):4d} objek {total:7d} segitiga, {len(bpy.data.materials)} material")

    U.save_blend(BLEND_PATH)
    if "--no-export" not in ARGS:
        os.makedirs(os.path.dirname(GLB_PATH), exist_ok=True)
        U.export_glb(GLB_PATH, PREFIX)
        U.save_blend(BLEND_PATH)


import bpy  # noqa: E402

build()
