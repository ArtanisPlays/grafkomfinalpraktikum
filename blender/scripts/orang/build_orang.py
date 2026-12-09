"""Paket orang (OR_): karakter manusia realistis dari MakeHuman (MPFB), semua aset CC0.

Jalankan dari root repo dengan profil Blender yang sudah berisi MPFB dan paket aset
(lihat siapkan_mpfb.py):

    set BLENDER_USER_RESOURCES=<folder profil>
    blender -b --python blender/scripts/orang/build_orang.py

Hasil:
    blender/orang.blend                          semua varian berjajar, bisa dibuka biasa
    praktikum-threejs-06/public/models/orang.glb satu armature per varian (rig game_engine)

Tiap varian = armature OR_<nama> dengan mesh OR_<nama>_<bagian>. Bagian yang warnanya
diatur per orang di Three (baju, celana, rok, hijab, celemek, kulit) teksturnya dijadikan
abu-abu dan materialnya membawa extras {"tint": bagian, "warna_rata": [r, g, b] linear}.
Pose diatur di Three (people.js); di sini semua varian dalam pose istirahat MakeHuman.
"""
import glob
import math
import os
import sys
import tempfile

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

try:
    from bl_ext.user_default.mpfb.services import HumanService, LocationService, TargetService
except ImportError as exc:  # pragma: no cover
    raise SystemExit("MPFB tidak ditemukan. Jalankan siapkan_mpfb.py dan set BLENDER_USER_RESOURCES.") from exc

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT_BLEND = os.path.join(REPO, "blender", "orang.blend")
OUT_GLB = os.path.join(REPO, "praktikum-threejs-06", "public", "models", "orang.glb")
PREFIX = "OR"
DATA = LocationService.get_user_data()
TMP = tempfile.mkdtemp(prefix="orang_tex_")

# Batas segitiga per bagian setelah decimate
TRI_LIMIT = {"badan": 4000, "rambut": 1500, "sepatu": 500, "hijab": 1800, "celemek": 400}
TRI_LIMIT_CLOTHES = 2000
TEX_SIZE = {"badan": 1024, "mata": 256, "alis": 256, "bulu_mata": 256, "rambut": 1024}
TEX_SIZE_CLOTHES = 1024
NORMAL_SIZE = 512

M = dict(gender=1.0, age=0.42, muscle=0.5, weight=0.48, height=0.6, proportions=0.6)
F = dict(gender=0.0, age=0.4, muscle=0.45, weight=0.5, height=0.55, proportions=0.6, cupsize=0.45)

VARIANTS = [
    dict(nama="pria_kemeja", macro=dict(M), skin="young_asian_male", hair="short02", alis="eyebrow001",
         pakaian=[("male_casualsuit01", "pakaian"), ("shoes05", "sepatu")]),
    dict(nama="pria_kaos", macro=dict(M, weight=0.42, muscle=0.55, height=0.66), skin="young_asian_male",
         hair="short04", alis="eyebrow004",
         pakaian=[("elvs_crude_t-shirt_male", "baju"), ("toigo_wool_pants", "celana"), ("shoes06", "sepatu")]),
    dict(nama="pria_polo", macro=dict(M, weight=0.58, height=0.52), skin="young_asian_male", hair="short03",
         alis="eyebrow002",
         pakaian=[("namuhekam_male_polo_shirt", "baju"), ("cortu_cargo_pants", "celana"), ("shoes01", "sepatu")]),
    dict(nama="pria_kantor", macro=dict(M, age=0.55, weight=0.55), skin="middleage_asian_male", hair="short01",
         alis="eyebrow001",
         pakaian=[("male_casualsuit03", "pakaian"), ("shoes04", "sepatu")]),
    dict(nama="wanita_rok", macro=dict(F), skin="young_asian_female", hijab=True, alis="eyebrow006",
         pakaian=[("toigo_fisherman_sweater", "baju"), ("toigo_long_full_skirt", "rok"), ("toigo_flats", "sepatu")]),
    dict(nama="wanita_celana", macro=dict(F, height=0.5, weight=0.55), skin="young_asian_female", hijab=True,
         alis="eyebrow007",
         pakaian=[("toigo_fisherman_sweater", "baju"), ("toigo_wool_pants", "celana"), ("shoes05", "sepatu")]),
    dict(nama="penjual_pria", macro=dict(M, age=0.62, weight=0.62, height=0.5), skin="middleage_asian_male",
         hair="short04", alis="eyebrow002", celemek=True,
         pakaian=[("elvs_crude_t-shirt_male", "baju"), ("toigo_wool_pants", "celana"), ("shoes03", "sepatu")]),
    dict(nama="penjual_wanita", macro=dict(F, age=0.6, weight=0.62, height=0.45), skin="young_asian_female",
         hijab=True, alis="eyebrow006", celemek=True,
         pakaian=[("toigo_fisherman_sweater", "baju"), ("toigo_wool_pants", "celana"), ("toigo_flats", "sepatu")]),
]
TINTED = {"baju", "celana", "rok", "hijab", "celemek"}
SPACING = 0.9


def asset(kind, name):
    hits = glob.glob(os.path.join(DATA, kind, name, "*.mhclo"))
    if not hits:
        raise FileNotFoundError(f"aset {kind}/{name} tidak ada di {DATA}")
    return hits[0]


def mesh_tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def set_active(ob):
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)


def apply_modifier(ob, name):
    set_active(ob)
    bpy.ops.object.modifier_apply(modifier=name)


# ---------------------------------------------------------------------------
# Pembuatan karakter MPFB
# ---------------------------------------------------------------------------

def create_character(v):
    macro = TargetService.get_default_macro_info_dict()
    macro.update(v["macro"])
    macro["race"] = {"asian": 0.85, "caucasian": 0.05, "african": 0.10}
    bm = HumanService.create_human(mask_helpers=True, detailed_helpers=True, extra_vertex_groups=True,
                                   feet_on_ground=False, scale=0.1, macro_detail_dict=macro)
    bm.use_shape_key_edit_mode = True
    HumanService.add_builtin_rig(bm, "game_engine", import_weights=True)
    skin = glob.glob(os.path.join(DATA, "skins", v["skin"], "*.mhmat"))[0]
    HumanService.set_character_skin(skin, bm, skin_type="MAKESKIN", material_instances=False)

    def add(path, kind):
        HumanService.add_mhclo_asset(path, bm, asset_type=kind, subdiv_levels=0, material_type="MAKESKIN")

    add(asset("eyes", "low-poly"), "eyes")
    add(asset("eyebrows", v["alis"]), "eyebrows")
    add(asset("eyelashes", "eyelashes02" if v["macro"]["gender"] < 0.5 else "eyelashes01"), "eyelashes")
    if v.get("hair"):
        add(asset("hair", v["hair"]), "hair")
    for name, _part in v["pakaian"]:
        add(asset("clothes", name), "Clothes")
    rig = bm.parent
    assert rig and rig.type == "ARMATURE"
    # feet_on_ground=True di MPFB hanya menggeser mesh, bukan rangka, sehingga tulang meleset ~0,9 m.
    # Karena itu karakter dibuat di titik asal MakeHuman (pinggul) lalu armature yang dinaikkan.
    # Ukur titik terendah dengan mask dimatikan (mask sepatu menyembunyikan telapak kaki), sepatu ikut dihitung.
    masks = [m for m in bm.modifiers if m.type == "MASK" and m.show_viewport]
    for m in masks:
        m.show_viewport = False
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    min_z = 1e9
    for ob in [o for o in rig.children if o.type == "MESH"]:
        me = ob.evaluated_get(dg).to_mesh()
        min_z = min(min_z, min((ob.matrix_world @ vt.co).z for vt in me.vertices))
        ob.evaluated_get(dg).to_mesh_clear()
    for m in masks:
        m.show_viewport = True
    rig.location.z -= min_z
    bpy.context.view_layer.update()
    return bm, rig


def classify_children(v, bm, rig):
    """Nama bagian untuk tiap mesh anak armature."""
    parts = {}
    clothes = {name: part for name, part in v["pakaian"]}
    for ob in rig.children:
        if ob.type != "MESH":
            continue
        if ob is bm:
            parts[ob] = "badan"
            continue
        nm = ob.name
        hit = next((c for c in sorted(clothes, key=len, reverse=True) if f".{c}" in nm), None)
        if hit:
            parts[ob] = clothes[hit]
        elif ".eyebrow" in nm:
            parts[ob] = "alis"
        elif ".eyelashes" in nm:
            parts[ob] = "bulu_mata"
        elif v.get("hair") and f".{v['hair']}" in nm:
            parts[ob] = "rambut"
        elif ".low-poly" in nm:
            parts[ob] = "mata"
        else:
            raise RuntimeError(f"bagian tidak dikenal: {ob.name}")
    return parts


def bake_shape_keys(ob):
    if ob.data.shape_keys:
        set_active(ob)
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)


# ---------------------------------------------------------------------------
# Hijab dan celemek: dibentuk dari permukaan badan, bobot tulang ikut dari badan
# ---------------------------------------------------------------------------

def bone_world(rig, name, tail=False):
    b = rig.data.bones[name]
    return rig.matrix_world @ (b.tail_local if tail else b.head_local)


def group_weights(ob, name):
    gi = ob.vertex_groups[name].index
    out = np.zeros(len(ob.data.vertices))
    for v in ob.data.vertices:
        for g in v.groups:
            if g.group == gi:
                out[v.index] = g.weight
    return out


def face_landmarks(bm, rig, eyes_ob):
    mw = bm.matrix_world
    head0 = bone_world(rig, "head")
    eye_pts = [eyes_ob.matrix_world @ v.co for v in eyes_ob.data.vertices]
    eye_z = sum(p.z for p in eye_pts) / len(eye_pts)
    eye_y = min(p.y for p in eye_pts)
    lips = group_weights(bm, "lips")
    lip_pts = [mw @ bm.data.vertices[i].co for i in np.nonzero(lips > 0.5)[0]]
    lip_z = sum(p.z for p in lip_pts) / len(lip_pts)
    return dict(head=head0, eye_z=eye_z, eye_y=eye_y, lip_z=lip_z, chin_z=lip_z - 0.05,
                brow_z=eye_z + 0.04, neck=bone_world(rig, "neck_01"),
                shoulder_x=abs(bone_world(rig, "upperarm_l").x))


def in_face(p, lm, margin=0.0):
    """Bukaan wajah (oval) di depan kepala."""
    if p.y > lm["head"].y - 0.025:
        return False
    cz = (lm["brow_z"] + lm["chin_z"]) / 2
    hz = (lm["brow_z"] - lm["chin_z"]) / 2 + margin
    hx = 0.058 + margin
    return (p.x / hx) ** 2 + ((p.z - cz) / hz) ** 2 <= 1.0


def copy_groups(src, dst):
    for g in src.vertex_groups:
        dst.vertex_groups.new(name=g.name)


def finish_skinned(ob, rig, src_groups_from=None):
    # data mesh dipindah ke ruang lokal rig: parent tanpa matrix_parent_inverse, aman untuk glTF
    ob.data.transform(rig.matrix_world.inverted() @ ob.matrix_world)
    ob.parent = rig
    ob.matrix_parent_inverse.identity()
    ob.matrix_basis.identity()
    mod = ob.modifiers.new("Armature", "ARMATURE")
    mod.object = rig


def boundary_loops(b):
    """Kelompok vertex tepi (bmesh) yang saling terhubung lewat edge tepi."""
    seen, loops = set(), []
    for start in [vv for vv in b.verts if any(e.is_boundary for e in vv.link_edges)]:
        if start in seen:
            continue
        comp, stack = [], [start]
        while stack:
            x = stack.pop()
            if x in seen:
                continue
            seen.add(x)
            comp.append(x)
            stack += [e.other_vert(x) for e in x.link_edges if e.is_boundary and e.other_vert(x) not in seen]
        loops.append(comp)
    return loops


def make_hijab(v, bm, rig, eyes_ob, col):
    lm = face_landmarks(bm, rig, eyes_ob)
    mw = bm.matrix_world
    head_w = group_weights(bm, "head")
    neck_w = group_weights(bm, "neck_01")
    sp3_w = group_weights(bm, "spine_03")
    clav_w = group_weights(bm, "clavicle_l") + group_weights(bm, "clavicle_r")
    arm_w = group_weights(bm, "upperarm_l") + group_weights(bm, "upperarm_r")
    body_w = group_weights(bm, "body")
    neck_z = lm["neck"].z
    cape_z = neck_z - 0.17
    sel = set()
    for vert in bm.data.vertices:
        i = vert.index
        if body_w[i] < 0.5:
            continue
        p = mw @ vert.co
        upper = head_w[i] + neck_w[i] > 0.25
        cape = p.z > cape_z + 0.06 * (abs(p.x) / max(lm["shoulder_x"], 1e-3)) ** 2 and arm_w[i] < 0.15 \
            and (sp3_w[i] + clav_w[i] + neck_w[i]) > 0.2
        if (upper or cape) and not in_face(p, lm):
            sel.add(i)

    me = bm.data.copy()
    me.name = f"{PREFIX}_{v['nama']}_hijab"
    b = bmesh.new()
    b.from_mesh(me)
    b.verts.ensure_lookup_table()
    drop = [f for f in b.faces if not all(vv.index in sel for vv in f.verts)]
    bmesh.ops.delete(b, geom=drop, context="FACES_ONLY")
    bmesh.ops.delete(b, geom=[vv for vv in b.verts if not vv.link_faces], context="VERTS")
    # buang pulau kecil (potongan seleksi terpisah, misalnya di bawah bibir)
    islands, seen = [], set()
    for f0 in b.faces:
        if f0 in seen:
            continue
        comp, stack = [], [f0]
        while stack:
            f = stack.pop()
            if f in seen:
                continue
            seen.add(f)
            comp.append(f)
            stack += [g for e in f.edges for g in e.link_faces if g not in seen]
        islands.append(comp)
    biggest = max(islands, key=len)
    small = [f for comp in islands if comp is not biggest for f in comp]
    if small:
        bmesh.ops.delete(b, geom=small, context="FACES_ONLY")
        bmesh.ops.delete(b, geom=[vv for vv in b.verts if not vv.link_faces], context="VERTS")
    b.normal_update()
    axis_y = lm["neck"].y
    cz = (lm["brow_z"] + lm["chin_z"]) / 2
    hz = (lm["brow_z"] - lm["chin_z"]) / 2
    hx = 0.058
    # loop tepi: yang terdekat ke tengah wajah = bukaan wajah, yang terbesar lainnya = tepi bawah kain,
    # sisanya lubang kecil (misalnya di telinga) yang ditutup supaya tidak ikut dianggap tepi wajah
    loops = boundary_loops(b)
    face_ctr = Vector((0.0, lm["eye_y"], cz))
    face_loop = min(loops, key=lambda lp: (sum((mw @ vv.co for vv in lp), Vector()) / len(lp) - face_ctr).length)
    others = sorted((lp for lp in loops if lp is not face_loop), key=len, reverse=True)
    for lp in others[1:]:
        edges = [e for vv in lp for e in vv.link_edges if e.is_boundary]
        bmesh.ops.holes_fill(b, edges=list(set(edges)), sides=len(lp))
    print(f"[ORANG]   hijab {v['nama']}: {len(loops)} loop tepi, wajah {len(face_loop)} vertex, ditutup {len(others) - 1}")
    rim = set(face_loop)
    rim_pts = [mw @ vv.co for vv in rim]
    # 1) haluskan kepala dulu (telinga dan tonjolan lain hilang), tepi wajah tetap di tempat
    for _ in range(30):
        bmesh.ops.smooth_vert(b, verts=[vv for vv in b.verts if vv not in rim and (mw @ vv.co).z > lm["chin_z"]],
                              factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    # telinga terlipat, butuh penghalusan jauh lebih banyak supaya tidak tercetak di kain
    ear = [vv for vv in b.verts if vv not in rim and abs((mw @ vv.co).x) > 0.05
           and abs((mw @ vv.co).z - lm["eye_z"]) < 0.06 and abs((mw @ vv.co).y - lm["head"].y) < 0.05]
    for _ in range(120):
        bmesh.ops.smooth_vert(b, verts=ear, factor=0.6, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    b.normal_update()
    # 2) tepi wajah diproyeksikan ke oval mulus (tidak bergerigi mengikuti poligon kulit)
    #    lalu ditempelkan kembali ke permukaan kulit (pipi melengkung ke belakang, y tidak boleh tetap)
    skin = bmesh.new()
    skin.from_mesh(bm.data)
    skin.transform(mw)
    tree = BVHTree.FromBMesh(skin)
    skin.free()
    for vv in rim:
        p = mw @ vv.co
        u, w = p.x / hx, (p.z - cz) / hz
        r = math.hypot(u, w)
        if r > 1e-4:
            p = Vector((p.x / r, p.y, cz + (p.z - cz) / r))
            hit = tree.find_nearest(p)
            if hit[0] is not None:
                p = hit[0]
            vv.co = mw.inverted() @ p
    # 3) vertex dalam yang ikut masuk ke bukaan wajah (efek penghalusan) didorong keluar dari oval
    for _ in range(3):
        for vv in b.verts:
            if vv in rim:
                continue
            p = mw @ vv.co
            if p.y > lm["head"].y or p.z < lm["chin_z"] - 0.04:
                continue
            r = math.hypot(p.x / hx, (p.z - cz) / hz)
            if r < 1.06:
                k = 1.06 / max(r, 1e-4)
                p = Vector((p.x * k, p.y, cz + (p.z - cz) * k))
                hit = tree.find_nearest(p)
                vv.co = mw.inverted() @ (hit[0] if hit[0] is not None else p)
        bmesh.ops.smooth_vert(b, verts=[vv for vv in b.verts if vv not in rim and (mw @ vv.co).z > lm["chin_z"] - 0.04
                                        and (mw @ vv.co).y < lm["head"].y], factor=0.5,
                              use_axis_x=True, use_axis_y=True, use_axis_z=True)
    # 4) relaksasi 4 ring di sekitar tepi (tepi dikunci) supaya segitiga terlipat dari tepi bertangga hilang,
    #    lalu ditempelkan lagi ke kulit
    ring, front = set(), set(rim)
    for _ in range(4):
        front = {e.other_vert(x) for x in front for e in x.link_edges} - rim - ring
        ring |= front
    ring = list(ring)
    for _ in range(20):
        bmesh.ops.smooth_vert(b, verts=ring, factor=0.6, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    for vv in ring:
        hit = tree.find_nearest(mw @ vv.co)
        if hit[0] is not None:
            vv.co = mw.inverted() @ hit[0]
    b.normal_update()
    for vv in b.verts:
        p = mw @ vv.co
        n = (mw.to_3x3() @ vv.normal).normalized()
        if p.z > lm["chin_z"]:
            # makin dekat ke tepi wajah makin tipis jaraknya, supaya tidak ada celah ke kulit
            dr = min(((p - q).length for q in rim_pts), default=1.0)
            t = min(1.0, dr / 0.045)
            t = t * t * (3 - 2 * t)
            d = 0.003 + t * (0.013 + (0.01 if p.y > lm["head"].y else 0.0))
            q = p + n * d
        else:
            # leher sampai bahu: kain jatuh dari dagu ke dada (kerucut), bukan menempel di leher
            t = min(1.0, (lm["chin_z"] - p.z) / max(lm["chin_z"] - cape_z, 1e-3))
            r_min = 0.085 + t * 0.09
            radial = Vector((p.x, p.y - axis_y, 0.0))
            r = radial.length
            q = p + n * 0.022
            if r < r_min and r > 1e-4:
                q = Vector((p.x * r_min / r, axis_y + (p.y - axis_y) * r_min / r, q.z))
        vv.co = mw.inverted() @ q
    for _ in range(8):
        bmesh.ops.smooth_vert(b, verts=[vv for vv in b.verts if vv not in rim and (mw @ vv.co).z < lm["eye_z"]], factor=0.5,
                              use_axis_x=True, use_axis_y=True, use_axis_z=True)
    b.to_mesh(me)
    b.free()
    ob = bpy.data.objects.new(me.name, me)
    col.objects.link(ob)
    ob.matrix_world = mw.copy()
    copy_groups(bm, ob)
    for mod_name in [m.name for m in ob.modifiers]:
        ob.modifiers.remove(ob.modifiers[mod_name])
    sol = ob.modifiers.new("Tebal", "SOLIDIFY")
    sol.thickness = 0.004
    sol.offset = 1.0
    apply_modifier(ob, "Tebal")
    finish_skinned(ob, rig)
    ob.data.materials.clear()

    # sembunyikan kepala dan leher badan di bawah hijab (kecuali wajah) supaya tidak tembus
    g = bm.vertex_groups.new(name="Delete.hijab")
    # semua kepala dan leher di luar wajah (termasuk telinga yang tidak ikut seleksi hijab)
    hide = [vt.index for vt in bm.data.vertices if body_w[vt.index] >= 0.5
            and head_w[vt.index] + neck_w[vt.index] > 0.25 and not in_face(mw @ vt.co, lm, margin=0.035)]
    g.add(hide, 1.0, "REPLACE")
    mk = bm.modifiers.new("Delete.hijab", "MASK")
    mk.vertex_group = "Delete.hijab"
    mk.invert_vertex_group = True
    return ob


def make_apron(v, bm, rig, col, cover_objs):
    """Celemek: kisi datar di depan badan, dibungkus ke permukaan baju/celana."""
    sp3 = bone_world(rig, "spine_03")
    pel = bone_world(rig, "pelvis")
    knee = bone_world(rig, "calf_l")
    top, bottom = sp3.z + 0.12, knee.z + 0.12
    w = 0.36
    nx, nz = 12, 26
    me = bpy.data.meshes.new(f"{PREFIX}_{v['nama']}_celemek")
    b = bmesh.new()
    rows = []
    for j in range(nz + 1):
        z = top + (bottom - top) * j / nz
        ww = w * (0.72 if z > pel.z + 0.18 else 1.0)  # bagian dada lebih sempit
        rows.append([b.verts.new((-ww / 2 + ww * i / nx, pel.y - 0.4, z)) for i in range(nx + 1)])
    uv = b.loops.layers.uv.new("UVMap")
    for j in range(nz):
        for i in range(nx):
            f = b.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
            for lp, (a, c) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[uv].uv = (a / nx, 1 - c / nz)
    b.to_mesh(me)
    b.free()
    ob = bpy.data.objects.new(me.name, me)
    col.objects.link(ob)

    # target bungkus: gabungan sementara badan + pakaian yang sudah dievaluasi
    dg = bpy.context.evaluated_depsgraph_get()
    tb = bmesh.new()
    for src in cover_objs:
        tmp = src.evaluated_get(dg).to_mesh()
        tmp.transform(src.matrix_world)
        tb.from_mesh(tmp)
        src.evaluated_get(dg).to_mesh_clear()
    tme = bpy.data.meshes.new("tmp_target")
    tb.to_mesh(tme)
    tb.free()
    target = bpy.data.objects.new("tmp_target", tme)
    col.objects.link(target)
    sw = ob.modifiers.new("Bungkus", "SHRINKWRAP")
    sw.target = target
    sw.wrap_method = "PROJECT"
    sw.use_project_y = True
    sw.use_negative_direction = False
    sw.use_positive_direction = True
    sw.wrap_mode = "OUTSIDE_SURFACE"
    sw.offset = 0.012
    apply_modifier(ob, "Bungkus")
    sm = ob.modifiers.new("Halus", "SMOOTH")
    sm.factor = 0.8
    sm.iterations = 12
    apply_modifier(ob, "Halus")
    sol = ob.modifiers.new("Tebal", "SOLIDIFY")
    sol.thickness = 0.003
    apply_modifier(ob, "Tebal")
    bpy.data.objects.remove(target)
    bpy.data.meshes.remove(tme)

    copy_groups(bm, ob)
    dt = ob.modifiers.new("Bobot", "DATA_TRANSFER")
    dt.object = bm
    dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}
    dt.vert_mapping = "POLYINTERP_NEAREST"
    dt.layers_vgroup_select_src = "ALL"
    dt.layers_vgroup_select_dst = "NAME"
    apply_modifier(ob, "Bobot")
    finish_skinned(ob, rig)
    return ob


# ---------------------------------------------------------------------------
# Material dan tekstur
# ---------------------------------------------------------------------------

def to_linear(c):
    c = np.asarray(c, dtype=np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def processed_image(src, key, size, gray=False, keep_alpha=False):
    """Salinan gambar yang diperkecil (dan dibuat abu-abu bila perlu), disimpan JPEG/PNG lalu di-pack."""
    name = f"{PREFIX}_{key}"
    if name in bpy.data.images:
        return bpy.data.images[name], bpy.data.images[name].get("warna_rata")
    im = src.copy()
    im.name = name
    if im.size[0] > size or im.size[1] > size:
        im.scale(min(size, im.size[0]), min(size, im.size[1]))
    px = np.empty(im.size[0] * im.size[1] * 4, dtype=np.float32)
    im.pixels.foreach_get(px)
    px = px.reshape(-1, 4)
    has_alpha = keep_alpha and px[:, 3].min() < 0.98
    mean = None
    if gray:
        lin = to_linear(px[:, :3])
        lum = lin @ np.array([0.2126, 0.7152, 0.0722])
        ref = np.percentile(lum, 85)
        lum = np.clip(lum / max(ref, 1e-4) * 0.8, 0, 1)
        px[:, :3] = to_srgb(lum)[:, None]
    if not has_alpha:
        px[:, 3] = 1.0
    opaque = (px[:, 3] > 0.5) & (px[:, :3].max(1) > 0.08)  # abaikan area UV kosong
    mean = to_linear(px[opaque, :3]).mean(0).tolist() if opaque.any() else [0.5, 0.5, 0.5]
    im.pixels.foreach_set(px.ravel())
    ext = "png" if has_alpha else "jpg"
    path = os.path.join(TMP, f"{name}.{ext}")
    im.filepath_raw = path
    im.file_format = "PNG" if has_alpha else "JPEG"
    im.save(filepath=path, quality=88) if not has_alpha else im.save(filepath=path)
    im.source = "FILE"
    im.filepath = path
    im.reload()
    im.pack()
    im["warna_rata"] = mean
    return im, mean


def source_images(mat):
    diff = norm = None
    for n in mat.node_tree.nodes:
        if n.type != "TEX_IMAGE" or not n.image:
            continue
        nm = n.image.name.lower()
        to = [l.to_node.type for o in n.outputs for l in o.links]
        if "NORMAL_MAP" in to or "norm" in nm:
            norm = norm or n.image
        elif "_ao" in nm or "BUMP" in to and "MIX_RGB" not in to:
            continue
        elif diff is None:
            diff = n.image
    return diff, norm


def build_material(v, part, ob, tint_color=None):
    old = ob.active_material
    diff, norm = source_images(old) if old and old.use_nodes else (None, None)
    name = f"{PREFIX}_{v['nama']}_{part}"
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tinted = part in TINTED
    alpha = part in ("rambut", "alis", "bulu_mata")
    rough = {"badan": 0.52, "mata": 0.15, "rambut": 0.6, "sepatu": 0.55, "hijab": 0.92, "celemek": 0.85}.get(part, 0.86)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = 0.0
    mean = [0.6, 0.6, 0.6]
    if diff is not None:
        size = TEX_SIZE.get(part, TEX_SIZE_CLOTHES)
        key = f"{os.path.splitext(diff.name)[0]}{'_abu' if tinted else ''}"
        im, mean = processed_image(diff, key, size, gray=tinted, keep_alpha=alpha)
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = im
        tex.location = (-500, 200)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if alpha:
            nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
            mat.surface_render_method = "DITHERED"
    else:
        c = tint_color or (0.8, 0.8, 0.8)
        bsdf.inputs["Base Color"].default_value = (*c, 1.0)
        mean = list(c)
    if norm is not None and part not in ("badan",):
        nim, _ = processed_image(norm, os.path.splitext(norm.name)[0], NORMAL_SIZE)
        nim.colorspace_settings.name = "Non-Color"
        nt_ = nt.nodes.new("ShaderNodeTexImage")
        nt_.image = nim
        nt_.location = (-500, -200)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.location = (-250, -200)
        nt.links.new(nt_.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    if tinted or part == "badan":
        mat["tint"] = "kulit" if part == "badan" else part
        mat["warna_rata"] = [round(x, 4) for x in mean]
    mat["bagian"] = part
    mat.use_backface_culling = part not in ("rambut", "alis", "bulu_mata", "hijab", "celemek", "rok")
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    return mat


# ---------------------------------------------------------------------------
# Penyelesaian per varian
# ---------------------------------------------------------------------------

def decimate(ob, limit):
    t = mesh_tris(ob)
    if t <= limit:
        return t
    d = ob.modifiers.new("Kurangi", "DECIMATE")
    d.ratio = limit / t
    d.use_collapse_triangulate = True
    set_active(ob)
    bpy.ops.object.modifier_move_to_index(modifier="Kurangi", index=0)
    apply_modifier(ob, "Kurangi")
    return mesh_tris(ob)


def apply_all_but_armature(ob):
    for m in [m.name for m in ob.modifiers if m.type != "ARMATURE"]:
        set_active(ob)
        bpy.ops.object.modifier_move_to_index(modifier=m, index=0)
        apply_modifier(ob, m)


def build_variant(v, index):
    col = bpy.data.collections.new(f"{PREFIX}_{v['nama']}")
    bpy.context.scene.collection.children.link(col)
    bm, rig = create_character(v)
    for ob in [rig] + list(rig.children):
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        col.objects.link(ob)
    parts = classify_children(v, bm, rig)

    # sepatu tidak menghapus kaki: orang lesehan bertelanjang kaki di Three (sepatu disembunyikan)
    for m in list(bm.modifiers):
        if m.type == "MASK" and any(m.vertex_group == f"Delete.{name}" for name, p in v["pakaian"] if p == "sepatu"):
            bm.modifiers.remove(m)
    bake_shape_keys(bm)
    eyes = next(o for o, p in parts.items() if p == "mata")
    if v.get("hijab"):
        hj = make_hijab(v, bm, rig, eyes, col)
        parts[hj] = "hijab"
    if v.get("celemek"):
        cover = [o for o, p in parts.items() if p in ("badan", "baju", "celana", "pakaian", "rok")]
        ap = make_apron(v, bm, rig, col, cover)
        parts[ap] = "celemek"

    stats = {}
    for ob, part in list(parts.items()):
        bake_shape_keys(ob)
        apply_all_but_armature(ob)
        limit = TRI_LIMIT.get(part, TRI_LIMIT_CLOTHES if part in ("baju", "celana", "rok", "pakaian") else 10 ** 6)
        stats[part] = decimate(ob, limit)
        build_material(v, part, ob, tint_color=(0.75, 0.75, 0.75) if part in ("hijab", "celemek") else None)
        ob.name = f"{PREFIX}_{v['nama']}_{part}"
        ob.data.name = ob.name
    for vg in [g for g in bm.vertex_groups if g.name.startswith("Delete.") or g.name in ("HelperGeometry", "JointCubes")]:
        bm.vertex_groups.remove(vg)
    rig.name = f"{PREFIX}_{v['nama']}"
    rig.data.name = rig.name
    rig.location.x += index * SPACING
    rig["tinggi"] = round(max((o.matrix_world @ Vector(c)).z for o in parts if parts[o] in ("badan", "rambut", "hijab") for c in o.bound_box), 3)
    print(f"[ORANG] {v['nama']:16s} {sum(stats.values()):6d} segitiga  " + ", ".join(f"{k} {n}" for k, n in stats.items()))
    return rig


def export(rigs):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    xs = {r: r.location.x for r in rigs}
    for r in rigs:
        r.location.x = 0.0  # di GLB semua varian di titik nol
    bpy.ops.export_scene.gltf(
        filepath=OUT_GLB, export_format="GLB", use_selection=False, export_apply=False,
        export_skins=True, export_animations=False, export_morph=False, export_yup=True,
        export_extras=True, export_image_format="AUTO", export_materials="EXPORT",
        export_def_bones=False, export_texcoords=True, export_normals=True)
    for r, x in xs.items():
        r.location.x = x


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    rigs = [build_variant(v, i) for i, v in enumerate(VARIANTS)]
    for m in [m for m in bpy.data.materials if not m.name.startswith(PREFIX + "_") and m.users == 0]:
        bpy.data.materials.remove(m)
    bpy.data.orphans_purge(do_recursive=True)
    for im in list(bpy.data.images):
        if not im.name.startswith(PREFIX + "_") and im.users == 0:
            bpy.data.images.remove(im)
    os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)
    export(rigs)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, compress=True)
    tot = sum(mesh_tris(o) for o in bpy.data.objects if o.type == "MESH")
    print(f"[ORANG] TOTAL {len(rigs)} varian, {tot} segitiga, {len([i for i in bpy.data.images if i.packed_file])} gambar")


main()
