"""Tangkapan layar ala viewport (Workbench) dari mebel-properti.blend.

    "D:/Blender/blender.exe" -b blender/mebel-properti.blend --python blender/scripts/mebel/render_preview.py -- <folder_output> [prefix]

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
shoot("01_overview", (0.5, -16.0, 11.0), (0.5, -1.0, 0.0), lens=24)
shoot("02_lesehan_kantin", (-4.0, -9.5, 3.2), (-4.0, -1.5, 0.3), lens=26)
shoot("03_printing_tanaman", (4.5, 1.0, 1.9), (3.6, 3.9, 1.0), lens=24)
shoot("04_tangga_perhatian", (8.6, -3.5, 1.9), (11.2, -2.2, 1.6), lens=28)
shoot("05_kucing", (4.95, -0.82, 0.42), (5.5, -0.1, 0.1), lens=45)
