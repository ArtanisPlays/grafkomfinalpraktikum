"""Bangun blender/semua-bagian.blend: keempat paket ditautkan (link) ke satu adegan.

Jalankan dari root repo:
    blender -b --factory-startup --python blender/scripts/integrasi/build_semua_bagian.py

File hasilnya hanya berisi tautan ke wing-a.blend, wing-b.blend, kedai.blend, dan
mebel-properti.blend (path relatif), jadi kecil dan otomatis ikut berubah kalau file
paket dibangun ulang. Semua paket memakai koordinat dunia yang sama, jadi posisinya
langsung pas. Tiap paket menjadi satu koleksi yang bisa disembunyikan di Outliner.
Objek tautan tidak bisa diedit di sini; edit lewat skrip paketnya masing-masing.
"""
import os

import bpy

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
BLEND_DIR = os.path.join(REPO, "blender")
OUT = os.path.join(BLEND_DIR, "semua-bagian.blend")

PACKAGES = [
    ("Wing A (aula, lesehan, kantor)", "wing-a.blend"),
    ("Wing B (paviliun baja, tangga, mezanin)", "wing-b.blend"),
    ("Kedai", "kedai.blend"),
    ("Mebel dan properti", "mebel-properti.blend"),
]


def clear_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)


def link_package(label, filename):
    path = os.path.join(BLEND_DIR, filename)
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    # simpan file dulu supaya path relatif "//" bisa dihitung
    with bpy.data.libraries.load(path, link=True, relative=True) as (src, dst):
        dst.collections = list(src.collections)
    loaded = [c for c in dst.collections if c is not None]
    children = {ch.name for c in loaded for ch in c.children}
    tops = [c for c in loaded if c.name not in children]
    parent = bpy.data.collections.new(label)
    bpy.context.scene.collection.children.link(parent)
    for c in tops:
        parent.children.link(c)
    n = len({o.name for c in tops for o in c.all_objects})
    print(f"[GABUNG] {label}: {len(tops)} koleksi, {n} objek")
    return n


def add_light_and_view():
    sun = bpy.data.lights.new("Matahari", "SUN")
    sun.energy = 3.0
    ob = bpy.data.objects.new("Matahari", sun)
    ob.rotation_euler = (0.75, 0.2, 0.9)
    bpy.context.scene.collection.objects.link(ob)
    w = bpy.context.scene.world or bpy.data.worlds.new("Langit")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.55, 0.65, 0.8, 1.0)
        bg.inputs["Strength"].default_value = 0.8
    bpy.context.scene.view_settings.view_transform = "AgX"
    for scr in bpy.data.screens:
        for area in scr.areas:
            if area.type == "VIEW_3D":
                for sp in area.spaces:
                    if sp.type == "VIEW_3D":
                        sp.shading.type = "MATERIAL"
                        sp.clip_end = 1000.0


def main():
    clear_scene()
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    total = sum(link_package(label, f) for label, f in PACKAGES)
    add_light_and_view()
    bpy.ops.wm.save_as_mainfile(filepath=OUT, relative_remap=True, compress=True)
    print(f"[GABUNG] total {total} objek -> {OUT}")


main()
