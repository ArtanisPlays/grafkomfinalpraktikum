"""Utilitas bersama untuk paket 4 (MP_).

Semua geometri aset dibangun di "ruang Three.js lokal" (Y atas, Z selatan)
supaya angka dari furniture.js / props.js bisa disalin apa adanya, lalu
dikonversi ke ruang Blender (Z atas, Y utara) dengan matriks M:

    Blender (X, Y, Z) = (x, -z, y)

M adalah rotasi murni +90 derajat di sumbu X, jadi sudut rotasi di sumbu
yang bersesuaian tetap sama nilainya (rotY Three = rot Z Blender).
"""

import json
import math
import os
import subprocess

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
SPEC_JS = os.path.join(REPO, "praktikum-threejs-06", "src", "scene", "layoutSpec.js")
SPEC_CACHE = os.path.join(HERE, "layout_spec_cache.json")

# Three -> Blender
M3 = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
M4 = M3.to_4x4()


# ---------------------------------------------------------------------------
# Spec
# ---------------------------------------------------------------------------
def load_spec():
    """Baca LAYOUT_SPEC langsung dari layoutSpec.js lewat Node.

    Bila Node tidak ada, pakai cache JSON terakhir yang tersimpan di repo.
    """
    url = "file:///" + SPEC_JS.replace("\\", "/")
    code = (
        f"import({json.dumps(url)}).then(m=>process.stdout.write("
        "JSON.stringify(m.LAYOUT_SPEC)))"
    )
    try:
        out = subprocess.run(
            ["node", "-e", code], capture_output=True, text=True, check=True, timeout=60
        ).stdout
        spec = json.loads(out)
        with open(SPEC_CACHE, "w", encoding="utf-8") as f:
            json.dump({"furniture": spec["furniture"], "props": spec["props"],
                       "staircase": spec["staircase"]}, f, indent=2)
        print("[MP] spec dibaca dari layoutSpec.js")
        return spec
    except Exception as exc:  # noqa: BLE001
        print(f"[MP] Node gagal ({exc}); memakai cache {SPEC_CACHE}")
        with open(SPEC_CACHE, encoding="utf-8") as f:
            return json.load(f)


# ---------------------------------------------------------------------------
# Matriks ruang Three
# ---------------------------------------------------------------------------
def t_rot(rx=0.0, ry=0.0, rz=0.0):
    """Euler Three.js urutan 'XYZ' (matriks = Rx * Ry * Rz)."""
    return (
        Matrix.Rotation(rx, 4, "X")
        @ Matrix.Rotation(ry, 4, "Y")
        @ Matrix.Rotation(rz, 4, "Z")
    )


def t_mat(pos=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    """Matriks lokal objek Three (T * R * S)."""
    s = Matrix.Diagonal(Vector((scale[0], scale[1], scale[2], 1.0)))
    return Matrix.Translation(Vector(pos)) @ t_rot(*rot) @ s


def three_to_blender_loc(x, y, z):
    return Vector((x, -z, y))


# ---------------------------------------------------------------------------
# Builder mesh: mengumpulkan primitif (dalam ruang Three) ke satu bmesh
# ---------------------------------------------------------------------------
class MeshBuilder:
    """Kumpulkan primitif per material ke satu mesh (Ctrl+J di dalam aset).

    Normal: wajah "flat" memakai normal wajahnya sendiri, wajah "smooth"
    (sisi silinder, bola, dan permukaan bevel) dirata-rata per verteks hanya
    dengan wajah smooth lain. Hasilnya setara "harden normals": bidang besar
    tetap rata, tepi bevel tampak membulat.
    """

    def __init__(self, name, seed=0):
        import random
        from mp_materials import TILE
        self.name = name
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.prim = self.bm.faces.layers.int.new("mp_prim")  # id primitif (untuk normal)
        self.weld = self.bm.faces.layers.int.new("mp_weld")  # grup weld (per primitif/panel)
        self.prim_count = 0
        self.weld_group = None
        self.mat_names = []
        self.rng = random.Random(seed)
        self.tile = TILE

    def jitter(self, amount):
        """Angka acak kecil (deterministik per seed) untuk variasi."""
        return self.rng.uniform(-amount, amount)

    def _metric_uv(self, tmp, dims, mat):
        """Proyeksi kotak metrik; U mengikuti sumbu terpanjang (arah serat)."""
        tu, tv = self.tile.get(mat, (1.0, 1.0))
        ou, ov = self.rng.random(), self.rng.random()
        uv = tmp.loops.layers.uv.active or tmp.loops.layers.uv.new("UVMap")
        g = max(range(3), key=lambda i: dims[i])
        for f in tmp.faces:
            n = f.normal
            a = max(range(3), key=lambda i: abs(n[i]))
            if a != g:
                ua, va = g, 3 - a - g
            else:
                rest = sorted((i for i in range(3) if i != a), key=lambda i: -dims[i])
                ua, va = rest
            for l in f.loops:
                co = l.vert.co
                l[uv].uv = (co[ua] / tu + ou, co[va] / tv + ov)

    def _mat_index(self, mat):
        if mat not in self.mat_names:
            self.mat_names.append(mat)
        return self.mat_names.index(mat)

    def _absorb(self, tmp, matrix, mat):
        """Salin bmesh sementara (ruang Three primitif) ke bmesh utama."""
        idx = self._mat_index(mat)
        full = M4 @ matrix
        flip = full.to_3x3().determinant() < 0
        tmp_uv = tmp.loops.layers.uv.active
        self.prim_count += 1
        vmap = {}
        for v in tmp.verts:
            vmap[v] = self.bm.verts.new(full @ v.co)
        for f in tmp.faces:
            loops = list(f.loops)
            if flip:
                loops.reverse()
            try:
                nf = self.bm.faces.new([vmap[l.vert] for l in loops])
            except ValueError:
                continue
            nf.material_index = idx
            nf.smooth = f.smooth
            nf[self.prim] = self.prim_count
            nf[self.weld] = self.weld_group if self.weld_group is not None else self.prim_count
            for nl, ol in zip(nf.loops, loops):
                nl[self.uv].uv = ol[tmp_uv].uv if tmp_uv else (0.0, 0.0)
        tmp.free()

    # -- primitif (semua ukuran mengikuti konvensi Three.js) ---------------
    def box(self, w, h, d, mat, pos=(0, 0, 0), rot=(0, 0, 0), parent=None,
            scale=(1, 1, 1), bevel=0.0, seg=2, uv="metric"):
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0, calc_uvs=True)
        for v in tmp.verts:
            v.co = Vector((v.co.x * w, v.co.y * h, v.co.z * d))
        for f in tmp.faces:
            f.smooth = False
        if bevel > 0:
            bevel = min(bevel, 0.45 * min(w, h, d))
            res = bmesh.ops.bevel(
                tmp, geom=list(tmp.edges), offset=bevel, offset_type="OFFSET",
                segments=seg, profile=0.5, affect="EDGES", clamp_overlap=True,
            )
            for f in res["faces"]:
                f.smooth = True
        tmp.normal_update()
        if uv == "metric":
            self._metric_uv(tmp, (w, h, d), mat)
        m = t_mat(pos, rot, scale)
        if parent is not None:
            m = parent @ m
        self._absorb(tmp, m, mat)

    def cylinder(self, r_top, r_bot, h, mat, seg=12, pos=(0, 0, 0), rot=(0, 0, 0),
                 parent=None, scale=(1, 1, 1), smooth=True, caps=True):
        tmp = bmesh.new()
        bmesh.ops.create_cone(
            tmp, cap_ends=caps, cap_tris=False, segments=seg,
            radius1=r_bot, radius2=r_top, depth=h, calc_uvs=True,
            matrix=Matrix.Rotation(-math.pi / 2, 4, "X"),  # sumbu Z -> Y (Three)
        )
        if smooth:
            for f in tmp.faces:
                f.smooth = len(f.verts) == 4
        m = t_mat(pos, rot, scale)
        if parent is not None:
            m = parent @ m
        self._absorb(tmp, m, mat)

    def cone(self, r, h, mat, seg=8, **kw):
        self.cylinder(0.0, r, h, mat, seg=seg, **kw)

    def sphere(self, r, mat, seg=12, rings=8, pos=(0, 0, 0), rot=(0, 0, 0),
               parent=None, scale=(1, 1, 1)):
        tmp = bmesh.new()
        bmesh.ops.create_uvsphere(
            tmp, u_segments=seg, v_segments=rings, radius=r, calc_uvs=True,
            matrix=Matrix.Rotation(-math.pi / 2, 4, "X"),
        )
        for f in tmp.faces:
            f.smooth = True
        m = t_mat(pos, rot, scale)
        if parent is not None:
            m = parent @ m
        self._absorb(tmp, m, mat)

    def panel(self, w, h, t, mat_front, mat_side, mat_back=None, segs=1, bend_r=None,
              pos=(0, 0, 0), rot=(0, 0, 0), parent=None, mirror_back=True):
        """Pelat w x h x t (ruang Three, muka depan +Z) dengan UV 0..1 di muka depan
        dan belakang (belakang dicerminkan agar tulisan terbaca dari belakang).

        bend_r: bila diisi, pelat dilengkungkan mengikuti silinder vertikal yang
        sumbunya berada di (0, *, -bend_r) relatif pusat pelat (dinding lengkung).
        """
        mat_back = mat_back or mat_side
        self.weld_group = -(self.prim_count + 1)   # semua lembar panel satu grup weld
        m = t_mat(pos, rot)
        if parent is not None:
            m = parent @ m

        def bend(p):
            if not bend_r:
                return p
            phi = p.x / bend_r
            r = bend_r + p.z
            return Vector((r * math.sin(phi), p.y, r * math.cos(phi) - bend_r))

        xs = [-w / 2 + w * i / segs for i in range(segs + 1)]
        smooth = bool(bend_r)

        def surface(quads, mat, expect, sm, uvs=None):
            tmp = bmesh.new()
            uvl = tmp.loops.layers.uv.new("UVMap")
            for qi, q in enumerate(quads):
                vs = [tmp.verts.new(c) for c in q]
                f = tmp.faces.new(vs)
                f.normal_update()
                if f.normal.dot(expect) < 0:
                    f.normal_flip()
                f.smooth = sm
                for l in f.loops:
                    c = l.vert.co
                    l[uvl].uv = uvs(c) if uvs else (0.5, 0.5)
            # verteks bersama antar quad supaya permukaan lengkung mulus
            bmesh.ops.remove_doubles(tmp, verts=tmp.verts, dist=1e-7)
            for v in tmp.verts:
                v.co = bend(v.co)
            tmp.normal_update()
            self._absorb(tmp, m, mat)

        hz = t / 2
        front = [[Vector((xs[i], -h / 2, hz)), Vector((xs[i + 1], -h / 2, hz)),
                  Vector((xs[i + 1], h / 2, hz)), Vector((xs[i], h / 2, hz))] for i in range(segs)]
        back = [[Vector((xs[i], -h / 2, -hz)), Vector((xs[i + 1], -h / 2, -hz)),
                 Vector((xs[i + 1], h / 2, -hz)), Vector((xs[i], h / 2, -hz))] for i in range(segs)]
        surface(front, mat_front, Vector((0, 0, 1)), smooth,
                lambda c: ((c.x + w / 2) / w, (c.y + h / 2) / h))
        surface(back, mat_back, Vector((0, 0, -1)), smooth,
                lambda c: ((1 - (c.x + w / 2) / w) if mirror_back else (c.x + w / 2) / w,
                           (c.y + h / 2) / h))
        sides = []
        for yy in (-h / 2, h / 2):
            sides += [[Vector((xs[i], yy, -hz)), Vector((xs[i + 1], yy, -hz)),
                       Vector((xs[i + 1], yy, hz)), Vector((xs[i], yy, hz))] for i in range(segs)]
        surface(sides[:segs], mat_side, Vector((0, -1, 0)), False)
        surface(sides[segs:], mat_side, Vector((0, 1, 0)), False)
        for xx, sgn in ((-w / 2, -1), (w / 2, 1)):
            q = [[Vector((xx, -h / 2, -hz)), Vector((xx, -h / 2, hz)),
                  Vector((xx, h / 2, hz)), Vector((xx, h / 2, -hz))]]
            surface(q, mat_side, Vector((sgn, 0, 0)), False)
        self.weld_group = None

    def lathe(self, profile, mat, seg=24, pos=(0, 0, 0), rot=(0, 0, 0), parent=None,
              smooth=True, twist=0.0, radial=None, v_scale=None, scale=(1, 1, 1)):
        """Permukaan putar (sumbu Y Three) dari profil [(r, y), ...].

        Urutan profil menentukan arah normal: naik di sisi luar -> normal keluar.
        twist : putaran (rad) per meter tinggi (pot bersegi terpilin)
        radial: fungsi f(sudut) pengali jari-jari (mis. rusuk pot)
        UV    : u = sudut / 2pi, v = panjang profil kumulatif (atau / v_scale).
        """
        tmp = bmesh.new()
        uvl = tmp.loops.layers.uv.new("UVMap")
        lens = [0.0]
        for (r0, y0), (r1, y1) in zip(profile, profile[1:]):
            lens.append(lens[-1] + math.hypot(r1 - r0, y1 - y0))
        total = v_scale or (lens[-1] or 1.0)
        rings = []
        for (r, y) in profile:
            if r < 1e-9:
                rings.append([tmp.verts.new((0.0, y, 0.0))] * (seg + 1))
                continue
            ring = []
            for j in range(seg + 1):
                a = 2 * math.pi * j / seg + twist * y
                rr = r * (radial(a) if radial else 1.0)
                ring.append(tmp.verts.new((rr * math.cos(a), y, rr * math.sin(a))))
            rings.append(ring)
        for i in range(len(profile) - 1):
            for j in range(seg):
                q = [rings[i][j], rings[i + 1][j], rings[i + 1][j + 1], rings[i][j + 1]]
                # u menurun searah sudut supaya tekstur tidak tercermin dari luar
                u0, u1 = 1 - j / seg, 1 - (j + 1) / seg
                uvq = [(u0, lens[i] / total), (u0, lens[i + 1] / total),
                       (u1, lens[i + 1] / total), (u1, lens[i] / total)]
                keep = [k for k in range(4) if q[k] not in q[:k]]
                if len(keep) < 3:
                    continue
                f = tmp.faces.new([q[k] for k in keep])
                f.smooth = smooth
                for l, k in zip(f.loops, keep):
                    l[uvl].uv = uvq[k]
        tmp.normal_update()
        m = t_mat(pos, rot, scale)
        if parent is not None:
            m = parent @ m
        self._absorb(tmp, m, mat)

    def grid_surface(self, grid, uvs, mat, parent=None, smooth=True, expect=None):
        """Permukaan dari grid titik (baris x kolom, ruang Three). Baris yang semua
        titiknya sama (ujung daun) dijadikan satu verteks."""
        tmp = bmesh.new()
        uvl = tmp.loops.layers.uv.new("UVMap")
        vg = []
        for row in grid:
            if all((p - row[0]).length < 1e-9 for p in row):
                v = tmp.verts.new(row[0])
                vg.append([v] * len(row))
            else:
                vg.append([tmp.verts.new(p) for p in row])
        for i in range(len(grid) - 1):
            for j in range(len(grid[0]) - 1):
                q = [vg[i][j], vg[i + 1][j], vg[i + 1][j + 1], vg[i][j + 1]]
                uq = [uvs[i][j], uvs[i + 1][j], uvs[i + 1][j + 1], uvs[i][j + 1]]
                keep = [k for k in range(4) if q[k] not in q[:k]]
                if len(keep) < 3:
                    continue
                f = tmp.faces.new([q[k] for k in keep])
                f.smooth = smooth
                for l, k in zip(f.loops, keep):
                    l[uvl].uv = uq[k]
        tmp.normal_update()
        if expect is not None:
            avg = sum((f.normal for f in tmp.faces), Vector())
            if avg.dot(expect) < 0:
                for f in tmp.faces:
                    f.normal_flip()
                tmp.normal_update()
        self._absorb(tmp, parent if parent is not None else Matrix.Identity(4), mat)

    def plane(self, w, h, mat, pos=(0, 0, 0), rot=(0, 0, 0), parent=None):
        """PlaneGeometry Three: di bidang XY, menghadap +Z."""
        tmp = bmesh.new()
        bmesh.ops.create_grid(tmp, x_segments=1, y_segments=1, size=0.5, calc_uvs=True)
        for v in tmp.verts:
            v.co = Vector((v.co.x * w, v.co.y * h, 0.0))
        m = t_mat(pos, rot)
        if parent is not None:
            m = parent @ m
        self._absorb(tmp, m, mat)

    def to_mesh(self, materials):
        me = bpy.data.meshes.new(self.name)
        bm = self.bm
        # merge by distance (1 mikron) per grup weld: menutup seam lathe dan sambungan
        # lembar panel, tanpa mengelas balok berbeda yang kebetulan bersentuhan.
        groups = {}
        for f in bm.faces:
            groups.setdefault(f[self.weld], set()).update(f.verts)
        for vs in groups.values():
            bmesh.ops.remove_doubles(bm, verts=[v for v in vs if v.is_valid], dist=1e-6)
        bm.faces.layers.int.remove(self.weld)
        bm.normal_update()
        # normal per loop (harden normals)
        # Kunci = (primitif, posisi): verteks kembar di seam UV satu primitif
        # ikut dirata-rata, tetapi primitif berbeda yang bersentuhan tidak.
        def key(f, v):
            c = v.co
            return (f[self.prim], round(c.x, 6), round(c.y, 6), round(c.z, 6))

        vsum = {}
        for f in bm.faces:
            if f.smooth:
                wgt = f.normal * max(f.calc_area(), 1e-9)
                for v in f.verts:
                    k = key(f, v)
                    vsum[k] = vsum.get(k, Vector()) + wgt
        loop_normals = []
        for f in bm.faces:
            for l in f.loops:
                k = key(f, l.vert)
                if f.smooth and k in vsum and vsum[k].length > 1e-12:
                    loop_normals.append(vsum[k].normalized())
                else:
                    loop_normals.append(f.normal.copy())
        bm.faces.layers.int.remove(self.prim)
        bm.to_mesh(me)
        bm.free()
        me.shade_smooth()
        me.normals_split_custom_set([tuple(n) for n in loop_normals])
        for name in self.mat_names:
            me.materials.append(materials[name])
        return me


# ---------------------------------------------------------------------------
# Objek dan koleksi
# ---------------------------------------------------------------------------
def get_collection(name, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(col)
    return col


def make_empty(name, collection, parent=None):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_type = "PLAIN_AXES"
    ob.empty_display_size = 0.3
    collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    return ob


def place(name, mesh, collection, three_pos=(0, 0, 0), rot_y=0.0, rot_x=0.0,
          parent=None, props=None):
    """Buat objek dari mesh (dipakai bersama = linked duplicate).

    Posisi diberikan dalam koordinat Three, rotasi:
      rot_x : rotasi di sumbu X lokal (diterapkan lebih dulu, mis. meja miring)
      rot_y : rotY Three = rotasi Z Blender
    Euler Blender 'XYZ' -> matriks Rz * Ry * Rx, sama dengan Three Ry(outer) * Rx(pivot).
    """
    ob = bpy.data.objects.new(name, mesh)
    collection.objects.link(ob)
    if parent is not None:
        ob.parent = parent
    ob.location = three_to_blender_loc(*three_pos)
    ob.rotation_mode = "XYZ"
    ob.rotation_euler = (rot_x, 0.0, rot_y)
    for k, v in (props or {}).items():
        ob[k] = v
    return ob


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    sc.unit_settings.length_unit = "METERS"


def tri_count(mesh):
    return sum(len(p.vertices) - 2 for p in mesh.polygons)
