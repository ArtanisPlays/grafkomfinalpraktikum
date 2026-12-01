"""Tangkapan layar ala viewport (Workbench) dari mebel-properti.blend.

    "D:/Blender/blender.exe" -b blender/mebel-properti.blend --python blender/scripts/mebel/render_preview.py -- <folder_output> [prefix] [grup] [engine]

grup   : blockout (default) | meja | printing | tanaman | kucing | semua
engine : workbench (default, seperti viewport solid) | eevee (material + tekstur)

Lantai bantu, garis drum tangga, dan kamera hanya dibuat sementara
(file .blend tidak disimpan ulang). Juga mencetak Z terendah tiap objek.
"""

import math
import os
import sys

import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = args[0] if args else os.path.join(os.path.dirname(bpy.data.filepath), "preview")
PREFIX = args[1] if len(args) > 1 else "mp"
GROUP = args[2] if len(args) > 2 else "blockout"
ENGINE = args[3] if len(args) > 3 else "workbench"
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene

# --- cek Z terendah (tidak boleh tembus lantai Z = 0) -----------------------
print("\n[MP] Z terendah per objek (bounding box dunia)")
bpy.context.view_layer.update()
for ob in sorted(bpy.data.objects, key=lambda o: o.name):
    if ob.type != "MESH":
        continue
    zs = [(ob.matrix_world @ v.co).z for v in ob.data.vertices]
    flag = "  <-- di bawah lantai" if min(zs) < -1e-4 else ""
    print(f"  {ob.name:40s} zmin={min(zs):8.4f}  zmax={max(zs):7.3f}{flag}")

# --- lantai bantu + penanda drum tangga (r 1.68 di building.js) -------------
bpy.ops.mesh.primitive_plane_add(size=1, location=(-1.0, -2.5, -0.001))
floor = bpy.context.active_object
floor.scale = (26, 14, 1)
fm = bpy.data.materials.new("tmp_lantai")
fm.diffuse_color = (0.55, 0.55, 0.52, 1)
floor.data.materials.append(fm)

bpy.ops.mesh.primitive_cylinder_add(radius=1.68, depth=1.675, vertices=48,
                                    location=(12.75, -1.5, 1.675 / 2))
drum = bpy.context.active_object
dm = bpy.data.materials.new("tmp_drum")
dm.diffuse_color = (0.9, 0.9, 0.9, 0.35)
drum.data.materials.append(dm)

# --- Workbench seperti viewport solid --------------------------------------
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light = "STUDIO"
sh.color_type = "MATERIAL"
sh.show_shadows = True
sh.show_cavity = True
sh.cavity_type = "BOTH"
sh.show_object_outline = True
sc.render.resolution_x = 1600
sc.render.resolution_y = 900
sc.render.film_transparent = False
sc.world = bpy.data.worlds.new("tmp_world") if sc.world is None else sc.world
sc.world.color = (0.18, 0.19, 0.21)

if ENGINE == "eevee":
    # Lampu sementara: matahari sore dari barat daya + langit abu terang
    sc.render.engine = "BLENDER_EEVEE"
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.55, 0.58, 0.62, 1)
    bg.inputs["Strength"].default_value = 0.9
    sun = bpy.data.objects.new("tmp_sun", bpy.data.lights.new("tmp_sun", "SUN"))
    sun.data.energy = 3.5
    sun.data.angle = 0.08
    sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
    sc.collection.objects.link(sun)
    fm.use_nodes = True
    fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.42, 0.4, 1)
    fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.35
    drum.hide_render = True
    sc.view_settings.view_transform = "AgX"


def shoot(name, loc, target, lens=28):
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam = bpy.data.objects.new(name, cam_data)
    sc.collection.objects.link(cam)
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    sc.render.filepath = os.path.join(OUT, f"{PREFIX}_{name}.png")
    bpy.ops.render.render(write_still=True)
    print(f"[MP] render: {sc.render.filepath}")


# Blender Y = -z Three: hall lesehan (z positif) ada di Y negatif.
SHOTS = {
    "blockout": [
        ("01_overview", (0.5, -16.0, 11.0), (0.5, -1.0, 0.0), 24),
        ("02_lesehan_kantin", (-4.0, -9.5, 3.2), (-4.0, -1.5, 0.3), 26),
        ("03_printing_tanaman", (4.5, 1.0, 1.9), (3.6, 3.9, 1.0), 24),
        ("04_tangga_perhatian", (8.6, -3.5, 1.9), (11.2, -2.2, 1.6), 28),
        ("05_kucing", (4.95, -0.82, 0.42), (5.5, -0.1, 0.1), 45),
    ],
    "meja": [
        ("meja_01_kantin", (-5.6, -1.9, 1.45), (-3.5, 0.35, 0.45), 30),
        ("meja_02_kantin_detail", (-9.35, -1.35, 0.75), (-8.45, -0.1, 0.33), 34),
        ("meja_03_lesehan", (-3.6, -3.75, 1.25), (-2.8, -2.2, 0.25), 32),
        ("meja_04_lesehan_detail", (-2.25, -2.85, 0.55), (-2.15, -2.35, 0.3), 45),
        ("meja_05_miring", (-4.3, -6.6, 0.9), (-5.5, -5.0, 0.35), 30),
        ("meja_06_miring_belakang", (-6.2, -3.6, 0.95), (-5.5, -5.0, 0.4), 30),
    ],
    "printing": [
        ("ps_01_depan", (2.0, 0.9, 1.45), (2.75, 3.2, 1.05), 30),
        ("ps_02_konsol", (2.55, 2.35, 1.5), (2.75, 3.15, 1.15), 32),
        ("ps_03_papan_biru", (-1.2, -1.95, 1.05), (-1.8, -0.35, 0.72), 32),
        ("ps_04_papan_biru_belakang", (-2.6, 1.6, 1.05), (-1.8, -0.35, 0.72), 32),
        ("ps_05_perhatian_tangga", (8.9, -3.4, 1.95), (11.2, -2.2, 1.85), 28),
        ("ps_06_perhatian_atas", (11.4, -0.6, 2.6), (11.2, -2.2, 1.8), 24),
        ("ps_07_lemari_perhatian2", (3.4, 0.2, 2.1), (3.75, 4.1, 2.2), 26),
    ],
    "tanaman": [
        ("tn_01_medium_printing", (3.95, 2.6, 0.95), (3.95, 3.9, 0.5), 32),
        ("tn_02_medium_close", (3.1, 3.2, 0.75), (3.1, 3.9, 0.5), 35),
        ("tn_03_tall", (9.3, 0.4, 1.3), (10.6, 1.9, 0.95), 30),
        ("tn_04_medium_tangga", (10.6, -1.0, 0.8), (11.3, -0.3, 0.45), 32),
        ("tn_05_laptop", (0.95, -2.75, 0.75), (0.6, -2.15, 0.38), 35),
        ("tn_06_laptop_close", (0.3, -2.55, 0.6), (0.45, -2.15, 0.41), 40),
        ("tn_07_botol", (-1.15, -5.75, 0.62), (-1.5, -5.2, 0.42), 40),
    ],
    "kucing": [
        ("kc_01_depan", (4.95, -0.82, 0.38), (5.5, -0.1, 0.12), 50),
        ("kc_02_samping_kiri", (5.95, -0.75, 0.32), (5.5, -0.1, 0.1), 50),
        ("kc_03_atas", (5.15, -0.45, 0.85), (5.5, -0.1, 0.05), 45),
        ("kc_04_belakang", (6.0, 0.45, 0.35), (5.5, -0.1, 0.1), 50),
        ("kc_05_wajah", (5.17, -0.55, 0.24), (5.43, -0.2, 0.19), 70),
    ],
}
SHOTS["semua"] = [s for k in SHOTS for s in SHOTS[k]]

for name, loc, target, lens in SHOTS[GROUP]:
    shoot(name, loc, target, lens)
