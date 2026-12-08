"""Render pratinjau sebuah .blend paket dari preset kamera layoutSpec.

    "D:/Blender/blender.exe" -b blender/wing-a.blend --python blender/scripts/common/render_preview.py -- <folder_keluaran> [workbench|eevee] [preset,preset,...] [lebar]

Preset kamera diambil dari LAYOUT_SPEC.cameraPresets (posisi/target dalam koordinat Three).
Preset tambahan khusus pratinjau ada di EXTRA di bawah.
"""

import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGS[0] if ARGS else os.path.join(HERE, "_preview")
ENGINE = ARGS[1] if len(ARGS) > 1 else "workbench"
WANT = ARGS[2].split(",") if len(ARGS) > 2 and ARGS[2] != "semua" else None
WIDTH = int(ARGS[3]) if len(ARGS) > 3 else 1280

EXTRA = {
    "atas": ([4.0, 38.0, 6.0], [4.0, 0.0, -2.0]),
    "barat": ([-24.0, 4.0, 2.0], [0.0, 3.0, 1.0]),
    "utara": ([4.0, 9.0, -24.0], [4.0, 3.0, 0.0]),
    "timur": ([34.0, 6.0, -5.0], [14.0, 3.0, -5.0]),
    "kantor": ([6.0, 1.7, 1.5], [8.5, 1.3, -4.5]),
    "skylight": ([0.0, 1.6, 4.5], [0.0, 6.4, 1.0]),
    "kedai": ([-3.5, 1.7, -0.2], [-3.5, 1.2, -5.5]),
    "mezanin_atas": ([-12.0, 5.0, -2.6], [6.0, 3.8, -4.5]),
    "tangga": ([9.0, 2.0, 4.5], [13.0, 1.8, -1.0]),
    "paviliun": ([12.5, 2.0, -13.6], [19.0, 1.5, -3.0]),
    "atap_dekat": ([24.0, 9.5, 6.0], [16.0, 6.0, -2.0]),
    "gudang": ([10.2, 1.2, -0.6], [11.9, 0.9, 0.4]),
    "pintu_staf": ([-4.2, 1.45, -4.6], [-4.1, 1.2, -6.4]),
}


def t2b(p):
    return Vector((p[0], -p[2], p[1]))


def spec_presets():
    import bk_util as U
    try:
        import json
        import subprocess
        url = "file:///" + os.path.join(U.APP, "src", "scene", "layoutSpec.js").replace("\\", "/")
        code = f"import({json.dumps(url)}).then(m=>process.stdout.write(JSON.stringify(m.LAYOUT_SPEC.cameraPresets)))"
        out = subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout
        return {p["id"]: (p["position"], p["target"]) for p in json.loads(out)}
    except Exception as exc:  # noqa: BLE001
        print("[preview] preset spec tidak terbaca:", exc)
        return {}


def setup(sc):
    if ENGINE == "eevee":
        sc.render.engine = "BLENDER_EEVEE"
        world = bpy.data.worlds.new("pratinjau")
        world.use_nodes = True
        bg = world.node_tree.nodes["Background"]
        sky = world.node_tree.nodes.new("ShaderNodeTexSky")
        world.node_tree.links.new(sky.outputs[0], bg.inputs[0])
        bg.inputs[1].default_value = 0.35
        sc.world = world
        sun = bpy.data.lights.new("matahari", "SUN")
        sun.energy = 3.0
        so = bpy.data.objects.new("matahari", sun)
        so.rotation_euler = (math.radians(50), math.radians(10), math.radians(140))
        sc.collection.objects.link(so)
        sc.view_settings.view_transform = "AgX"
        sc.render.resolution_percentage = 100
        try:
            sc.eevee.taa_render_samples = 16
        except AttributeError:
            pass
    else:
        sc.render.engine = "BLENDER_WORKBENCH"
        sh = sc.display.shading
        sh.light = "STUDIO"
        sh.color_type = "TEXTURE"
        sh.show_shadows = True
        sh.show_cavity = True
        sh.cavity_type = "WORLD"
        sh.show_object_outline = False
    sc.render.resolution_x = WIDTH
    sc.render.resolution_y = int(WIDTH * 9 / 16)
    sc.render.image_settings.file_format = "PNG"


def main():
    sc = bpy.context.scene
    for col in list(bpy.data.collections):
        if col.name.endswith("_EKSPOR"):
            bpy.data.collections.remove(col)
    setup(sc)
    cam = bpy.data.cameras.new("pratinjau")
    cam.lens = 24
    cam.clip_end = 400
    co = bpy.data.objects.new("pratinjau", cam)
    sc.collection.objects.link(co)
    sc.camera = co
    presets = {**spec_presets(), **EXTRA}
    os.makedirs(OUT, exist_ok=True)
    stem = os.path.splitext(os.path.basename(bpy.data.filepath))[0]
    for pid, (pos, tgt) in presets.items():
        if WANT and pid not in WANT:
            continue
        p, t = t2b(pos), t2b(tgt)
        co.location = p
        co.rotation_euler = (t - p).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(OUT, f"{stem}_{pid}_{ENGINE}.png")
        bpy.ops.render.render(write_still=True)
        print("[preview]", sc.render.filepath)


main()
