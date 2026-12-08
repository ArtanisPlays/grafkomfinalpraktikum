"""Kucing kampus (MP_kucing + MP_kucing_kepala), pose rebahan statis tanpa rig.

Alur:
  1. Bentuk organik disusun dari metaball (badan, pinggul, dada, leher, kaki;
     ekor famili terpisah; kepala dengan pipi, moncong, dagu, hidung).
     Ukuran dan posisi mengikuti buildCat() props.js (ruang lokal kucing,
     koordinat Three, kucing menghadap +Z, sisi kiri kucing = +X).
  2. Metaball -> remesh voxel (kerangka quad) -> Subdivision Surface.
  3. Perut diratakan tepat di lantai (Y = 0), tidak menembus lantai.
  4. Telinga: cangkang tipis berujung runcing, muka depan cekung.
  5. Badan + ekor dan kepala + telinga di-unwrap bersama (Smart UV, satu atlas),
     lalu pola bulu (putih, pelana dan ekor taupe, bercak cokelat tua di mata
     dan telinga kiri, telinga dalam merah muda, hidung) di-rasterisasi ke
     tekstur 2048 dengan numpy, plus normal map serat bulu.
  6. Mata (iris biru, pupil vertikal, kilau) dan kumis (plane tipis berkanal
     alpha, PNG) ditambahkan setelah unwrap.
Tanpa hair particle (tidak ikut terekspor ke glTF).
"""

import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import mp_textures as T
from mp_util import M3

K = 1.0 / 0.574            # radius elemen metaball -> permukaan (hasil kalibrasi)
NECK = Vector((0.0, 0.15, 0.115))   # pivot leher (ruang lokal kucing, Three)

W_, TP, DK, PK = 0xF4F1EA, 0x8B8076, 0x433831, 0xE89CA6

BODY = [  # (pusat, jari-jari x y z), Three, ruang lokal kucing
    ((0.0, 0.080, -0.030), (0.110, 0.085, 0.175)),   # badan
    ((0.065, 0.072, -0.120), (0.070, 0.075, 0.085)),  # pinggul kiri
    ((-0.065, 0.072, -0.120), (0.070, 0.075, 0.085)),  # pinggul kanan
    ((0.0, 0.095, 0.095), (0.085, 0.085, 0.075)),    # dada / bahu
    ((0.0, 0.135, 0.120), (0.055, 0.050, 0.050)),    # leher
    ((0.042, 0.022, 0.175), (0.026, 0.022, 0.055)),  # kaki depan (terlipat ke depan)
    ((-0.042, 0.022, 0.175), (0.026, 0.022, 0.055)),
    ((0.105, 0.022, -0.075), (0.028, 0.020, 0.050)),  # kaki belakang
    ((-0.105, 0.022, -0.075), (0.028, 0.020, 0.050)),
]
HEAD = [
    ((0.0, 0.195, 0.175), (0.080, 0.072, 0.075)),    # tempurung
    ((0.038, 0.172, 0.205), (0.042, 0.038, 0.040)),  # pipi
    ((-0.038, 0.172, 0.205), (0.042, 0.038, 0.040)),
    ((0.0, 0.168, 0.235), (0.032, 0.026, 0.030)),    # moncong
    ((0.0, 0.155, 0.225), (0.022, 0.018, 0.022)),    # dagu
    ((0.0, 0.188, 0.252), (0.011, 0.009, 0.010)),    # tonjolan hidung
]
# ekor dari props.js (melingkar di sisi kiri), x sedikit keluar agar rebah di samping pinggul
TAIL_PTS = [(0.0, 0.065, -0.19), (0.03, 0.04, -0.24), (0.095, 0.03, -0.235), (0.145, 0.025, -0.165),
            (0.16, 0.022, -0.07), (0.148, 0.02, 0.02), (0.118, 0.018, 0.085)]
EYES = [(0.034, 0.204, 0.239), (-0.034, 0.204, 0.239)]
EYE_R = 0.0195
NOSE = (0.0, 0.19, 0.262)
PATCH = (0.042, 0.229, 0.207)      # bercak cokelat tua (kode: kepala + (0.042, 0.034, 0.032))
EARS = [(0.048, 0.250, 0.165, 1), (-0.048, 0.250, 0.165, -1)]


def b3(p):
    return Vector((p[0], -p[2], p[1]))


def _link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------------------
# Spline ekor (Catmull-Rom)
# ---------------------------------------------------------------------------
def tail_samples(n=16):
    P = [Vector(p) for p in TAIL_PTS]
    P = [P[0]] + P + [P[-1]]
    out = []
    segs = len(P) - 3
    for i in range(n):
        t = i / (n - 1) * segs
        k = min(int(t), segs - 1)
        u = t - k
        p0, p1, p2, p3 = P[k], P[k + 1], P[k + 2], P[k + 3]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u
                          + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    return out


# ---------------------------------------------------------------------------
# Metaball -> remesh -> subdivision
# ---------------------------------------------------------------------------
def _metaball(name, elems, res, offset=Vector()):
    mb = bpy.data.metaballs.new(name)
    mb.resolution = mb.render_resolution = res
    ob = _link(bpy.data.objects.new(name, mb))
    for c, r in elems:
        e = mb.elements.new(type="ELLIPSOID")
        e.co = b3(Vector(c) - offset)
        e.radius = K
        e.size_x, e.size_y, e.size_z = r[0], r[2], r[1]
    return ob


def _solidify(mb_ob, voxel, subdiv, name, target_tris):
    """Metaball -> remesh voxel (quad) -> Subdivision Surface -> Decimate ke target."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    raw = bpy.data.meshes.new_from_object(mb_ob.evaluated_get(dg))
    tmp = _link(bpy.data.objects.new(name + "_tmp", raw))
    m = tmp.modifiers.new("remesh", "REMESH")
    m.mode = "VOXEL"
    m.voxel_size = voxel
    s = tmp.modifiers.new("subsurf", "SUBSURF")
    s.levels = s.render_levels = subdiv
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    probe = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    tris = sum(len(p.vertices) - 2 for p in probe.polygons)
    bpy.data.meshes.remove(probe)
    if tris > target_tris:
        d = tmp.modifiers.new("decimate", "DECIMATE")
        d.decimate_type = "COLLAPSE"
        d.ratio = target_tris / tris
        d.use_symmetry = False
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    me.name = name
    data = mb_ob.data
    bpy.data.objects.remove(tmp)
    bpy.data.meshes.remove(raw)
    bpy.data.objects.remove(mb_ob)
    bpy.data.metaballs.remove(data)
    return me


def _set_part(me, part):
    a = me.attributes.get("mp_part") or me.attributes.new("mp_part", "INT", "FACE")
    a.data.foreach_set("value", [part] * len(me.polygons))


# ---------------------------------------------------------------------------
# Telinga: cangkang tipis (muka depan cekung, belakang cembung, ujung runcing)
# ---------------------------------------------------------------------------
def _ear_mesh(name, offset):
    bm = bmesh.new()
    H, Wd = 0.062, 0.058
    rows, cols = 6, 6
    for bx, by, bz, s in EARS:
        R = (Matrix.Translation(Vector((bx, by, bz)))
             @ Matrix.Rotation(s * 0.30, 4, "Y")      # menghadap sedikit keluar
             @ Matrix.Rotation(-s * 0.28, 4, "Z")     # ujung melebar ke samping
             @ Matrix.Rotation(-0.12, 4, "X"))        # sedikit condong ke belakang
        sheets = []
        for depth in (-0.006, -0.013):                # depan (cekung), belakang
            grid = []
            for i in range(rows + 1):
                v = i / rows
                w = Wd * 0.5 * (1 - v) ** 0.85
                row = []
                for j in range(cols + 1):
                    u = j / cols * 2 - 1
                    z = depth * (1 - u * u) * (1 - v) ** 0.7 + 0.004 * (1 - v)
                    p = R @ Vector((u * w, v * H - 0.012, z))
                    row.append(p - offset)
                grid.append(row)
            sheets.append(grid)
        vmap = {}

        def vert(sheet, i, j):
            # tepi kiri/kanan dan ujung dipakai bersama kedua lembar
            if i == rows:
                key = ("tip",)
            elif j in (0, cols):
                key = ("edge", i, j)
            else:
                key = (sheet, i, j)
            if key not in vmap:
                vmap[key] = bm.verts.new(b3(sheets[sheet][i][j]))
            return vmap[key]

        for sheet in (0, 1):
            for i in range(rows):
                for j in range(cols):
                    q = [vert(sheet, i, j), vert(sheet, i, j + 1), vert(sheet, i + 1, j + 1),
                         vert(sheet, i + 1, j)]
                    q = [x for k, x in enumerate(q) if x not in q[:k]]
                    if len(q) < 3:
                        continue
                    if sheet == 1:
                        q.reverse()
                    try:
                        bm.faces.new(q)
                    except ValueError:
                        pass
        # tutup pangkal telinga (tertanam di kepala) agar cangkang tertutup
        base_loop = [vert(0, 0, j) for j in range(cols + 1)] + [vert(1, 0, j) for j in range(cols - 1, 0, -1)]
        try:
            bm.faces.new(base_loop)
        except ValueError:
            pass
        vmap.clear()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # pastikan muka depan (cekung) menghadap +Z Three (= -Y Blender)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


# ---------------------------------------------------------------------------
# Noise 3D (value noise ber-hash, vektor numpy)
# ---------------------------------------------------------------------------
def _hash3(ix, iy, iz, seed):
    h = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 144665) & 0xFFFFFFFF
    h = (h ^ (h >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def noise3(P, freq, seed=0, octaves=3):
    out = np.zeros(len(P))
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        Q = P * freq * (2 ** o) + 17.0
        i0 = np.floor(Q).astype(np.int64)
        f = Q - i0
        f = f * f * (3 - 2 * f)
        acc = np.zeros(len(P))
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    wgt = ((f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1])
                           * (f[:, 2] if dz else 1 - f[:, 2]))
                    acc += wgt * _hash3(i0[:, 0] + dx, i0[:, 1] + dy, i0[:, 2] + dz, seed + o)
        out += amp * acc
        tot += amp
        amp *= 0.5
    return out / tot


def _ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------
# Pola bulu (fungsi warna di ruang lokal kucing)
# ---------------------------------------------------------------------------
def coat_color(P, N, part):
    white, taupe, dark, pink = (T.hexrgb(c) for c in (W_, TP, DK, PK))
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    n1 = noise3(P, 14, 1)
    n2 = noise3(P, 7, 2)
    col = np.tile(white, (len(P), 1)) * (0.95 + 0.05 * noise3(P, 30, 3))[:, None]

    # badan: pelana taupe di punggung dan pinggul, bercak cokelat di dalamnya
    b = part == 0
    saddle = _ss(0.118, 0.142, y + 0.03 * (n1 - 0.5)) * _ss(0.10, 0.02, z + 0.03 * (n2 - 0.5))
    hips = _ss(0.075, 0.105, y + 0.03 * (n1 - 0.5)) * _ss(-0.04, -0.11, z)
    m = np.maximum(saddle, hips) * b
    col = col * (1 - m[:, None]) + taupe * m[:, None]
    d = _ss(0.66, 0.72, noise3(P, 9, 4)) * m * 0.75
    col = col * (1 - d[:, None]) + dark * d[:, None]

    # ekor: taupe dengan cincin cokelat tua, ujung gelap
    t = part == 1
    if t.any():
        S = np.array([list(p) for p in tail_samples(64)])
        idx = np.argmin(((P[t][:, None, :] - S[None, :, :]) ** 2).sum(-1), axis=1) / 63.0
        ring = _ss(0.1, 0.35, np.sin(idx * np.pi * 2 * 5.5)) * 0.85
        ring = np.maximum(ring, _ss(0.85, 0.95, idx))
        tc = taupe * (1 - ring[:, None]) + dark * ring[:, None]
        col[t] = tc * (0.92 + 0.08 * n1[t])[:, None]

    # kepala: bercak cokelat tua di mata/alis kiri, tengkuk taupe, hidung merah muda
    h = part == 2
    dp = np.linalg.norm(P - np.array(PATCH), axis=1) + 0.012 * (n1 - 0.5)
    patch = _ss(0.056, 0.046, dp) * h
    nape = _ss(0.235, 0.26, y) * _ss(0.19, 0.15, z) * h * 0.6
    col = col * (1 - nape[:, None]) + taupe * nape[:, None]
    col = col * (1 - patch[:, None]) + dark * patch[:, None]
    for ex, ey, ez in EYES:   # garis mata gelap
        de = np.sqrt((x - ex) ** 2 + (y - ey) ** 2 * 1.4 + (z - ez) ** 2)
        rim = _ss(EYE_R + 0.0035, EYE_R + 0.001, de) * h * 0.75
        col = col * (1 - rim[:, None]) + dark * rim[:, None]
    # hidung segitiga terbalik + garis mulut tipis
    dx, dy = x - NOSE[0], y - NOSE[1]
    dn = np.sqrt(dx * dx * (1 + np.maximum(0, -dy) * 160) + (dy * 1.4) ** 2) + (z < 0.24) * 1.0
    nose = _ss(0.0095, 0.0075, dn) * h
    # garis tengah di bawah hidung (dy -0,006 .. -0,016)
    mouth = (_ss(0.0016, 0.0006, np.abs(dx)) * _ss(-0.006, -0.008, dy) * _ss(-0.018, -0.015, dy)
             * (z > 0.24)) * h * 0.7
    col = col * (1 - mouth[:, None]) + dark * mouth[:, None]
    col = col * (1 - nose[:, None]) + pink * 0.85 * nose[:, None]

    # telinga: luar kiri cokelat tua, luar kanan taupe; dalam merah muda
    e = part == 3
    outer = np.where(x > 0, 1.0, 0.0)
    ec = dark * outer[:, None] + taupe * (1 - outer)[:, None]
    inner = _ss(0.1, 0.55, N[:, 2]) * _ss(0.29, 0.262, y)
    ec = ec * (1 - inner[:, None]) + pink * inner[:, None]
    col[e] = ec[e]
    return np.clip(col, 0, 1)


# ---------------------------------------------------------------------------
# Rasterisasi atlas UV
# ---------------------------------------------------------------------------
def _gather(me, offset):
    me.calc_loop_triangles()
    nt = len(me.loop_triangles)
    loops = np.zeros(nt * 3, np.int64)
    me.loop_triangles.foreach_get("loops", loops)
    vidx = np.zeros(nt * 3, np.int64)
    me.loop_triangles.foreach_get("vertices", vidx)
    pidx = np.zeros(nt, np.int64)
    me.loop_triangles.foreach_get("polygon_index", pidx)
    uv = np.zeros(len(me.loops) * 2)
    me.uv_layers.active.data.foreach_get("uv", uv)
    co = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    vn = np.zeros(len(me.vertices) * 3)
    me.vertex_normals.foreach_get("vector", vn)
    vn = vn.reshape(-1, 3)
    part = np.zeros(len(me.polygons), np.int64)
    me.attributes["mp_part"].data.foreach_get("value", part)
    three = np.stack([co[:, 0], co[:, 2], -co[:, 1]], 1) + np.array(offset)
    tn = np.stack([vn[:, 0], vn[:, 2], -vn[:, 1]], 1)
    return (uv.reshape(-1, 2)[loops].reshape(nt, 3, 2), three[vidx].reshape(nt, 3, 3),
            tn[vidx].reshape(nt, 3, 3), part[pidx])


def bake_coat(meshes_offsets, size=2048):
    pix, Ps, Ns, parts = [], [], [], []
    for me, off in meshes_offsets:
        UV, PP, NN, PT = _gather(me, off)
        for k in range(len(UV)):
            a, b, c = UV[k] * size - 0.5
            x0, x1 = int(np.floor(min(a[0], b[0], c[0]))) - 1, int(np.ceil(max(a[0], b[0], c[0]))) + 1
            y0, y1 = int(np.floor(min(a[1], b[1], c[1]))) - 1, int(np.ceil(max(a[1], b[1], c[1]))) + 1
            xs, ys = np.meshgrid(np.arange(max(x0, 0), min(x1, size - 1) + 1),
                                 np.arange(max(y0, 0), min(y1, size - 1) + 1))
            xs, ys = xs.ravel(), ys.ravel()
            den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(den) < 1e-12 or len(xs) == 0:
                continue
            l0 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / den
            l1 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / den
            l2 = 1 - l0 - l1
            ins = (l0 > -0.02) & (l1 > -0.02) & (l2 > -0.02)
            if not ins.any():
                continue
            L = np.stack([l0[ins], l1[ins], l2[ins]], 1).clip(0, 1)
            L /= L.sum(1, keepdims=True)
            pix.append(np.stack([ys[ins], xs[ins]], 1))
            Ps.append(L @ PP[k])
            Ns.append(L @ NN[k])
            parts.append(np.full(ins.sum(), PT[k]))
    pix = np.concatenate(pix)
    P, N, part = np.concatenate(Ps), np.concatenate(Ns), np.concatenate(parts)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    col = coat_color(P, N, part)
    img = np.zeros((size, size, 3))
    filled = np.zeros((size, size), bool)
    img[pix[:, 0], pix[:, 1]] = col
    filled[pix[:, 0], pix[:, 1]] = True
    # bleed: isi piksel kosong di tepi pulau UV agar tidak ada garis seam
    for _ in range(12):
        acc = np.zeros_like(img)
        cnt = np.zeros((size, size))
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            acc += np.roll(np.roll(img * filled[..., None], dy, 0), dx, 1)
            cnt += np.roll(np.roll(filled, dy, 0), dx, 1)
        new = (~filled) & (cnt > 0)
        img[new] = acc[new] / cnt[new][:, None]
        filled |= new
    img[~filled] = T.hexrgb(W_)
    # serat bulu halus (ruang tekstur)
    rng = np.random.default_rng(907)
    fur = T.fbm(size, size, 512, 96, rng, 2)
    img *= (0.9 + 0.16 * fur)[..., None]
    img = img[::-1]  # baris 0 = atas gambar (v = 1)
    nrm = T.normal_from_height(fur, 2.0)[::-1]
    return (T.to_image("MP_tex_bulu_kucing_col", np.clip(img, 0, 1), quality=92),
            T.to_image("MP_tex_bulu_kucing_nrm", nrm, True, 92))


# ---------------------------------------------------------------------------
# Mata dan kumis
# ---------------------------------------------------------------------------
def eye_texture(size=256):
    yy, xx = (np.mgrid[0:size, 0:size] + 0.5) / size * 2 - 1
    yy = -yy
    r = np.sqrt(xx * xx + yy * yy)
    ang = np.arctan2(yy, xx)
    rng = np.random.default_rng(55)
    iris_base = T.hexrgb(0x7EC8E3)
    streak = 0.93 + 0.07 * np.sin(ang * 31 + 4 * T.value_noise(size, size, 8, 8, rng))
    streak *= 0.94 + 0.12 * T.value_noise(size, size, 32, 32, rng)
    col = iris_base * (streak * (1.05 - 0.35 * r))[..., None]
    limbal = _ss(0.62, 0.78, r)
    col = col * (1 - limbal[..., None]) + np.array([0.08, 0.12, 0.16]) * limbal[..., None]
    pupil = (np.abs(xx) < 0.09 * np.sqrt(np.clip(1 - (yy / 0.62) ** 2, 0, 1))).astype(float)
    pupil = np.clip(pupil, 0, 1)
    col = col * (1 - pupil[..., None]) + np.array([0.02, 0.02, 0.03]) * pupil[..., None]
    glint = _ss(0.09, 0.05, np.sqrt((xx + 0.25) ** 2 + (yy - 0.3) ** 2))
    col = col * (1 - glint[..., None]) + glint[..., None] * 0.97
    return T.to_image("MP_tex_kucing_mata", np.clip(col, 0, 1), quality=95)


def whisker_texture(w=512, h=64):
    """PNG RGBA: 3 helai kumis putih meruncing di atas latar transparan."""
    import os
    rgba = np.zeros((h, w, 4))
    xs = np.arange(w) / w
    for k, (y0, curve) in enumerate(((0.25, 0.05), (0.5, 0.0), (0.75, -0.05))):
        yc = (y0 + curve * xs ** 2) * h
        thick = 1.6 * (1 - xs) + 0.4
        d = np.abs(np.arange(h)[:, None] - yc[None, :])
        a = np.clip(thick[None, :] - d + 0.5, 0, 1) * (1 - xs[None, :] ** 3)
        rgba[..., 3] = np.maximum(rgba[..., 3], a)
    rgba[..., :3] = 0.96
    rgba = rgba[::-1]
    img = bpy.data.images.new("MP_tex_kucing_kumis", w, h, alpha=True)
    img.pixels.foreach_set(rgba.astype(np.float32).ravel())
    os.makedirs(T.TMP, exist_ok=True)
    path = os.path.join(T.TMP, "MP_tex_kucing_kumis.png")
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    img = bpy.data.images.load(path)
    img.name = "MP_tex_kucing_kumis"
    img.pack()
    return img


def _eyes_whiskers_mesh(name, offset):
    """Bola mata (UV planar dari depan) + kartu kumis. Material slot 0 = mata, 1 = kumis."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    for ex, ey, ez in EYES:
        s = 1 if ex > 0 else -1
        R = (Matrix.Translation(b3(Vector((ex, ey, ez)) - offset))
             @ Matrix.Rotation(s * 0.28, 4, "Z")
             @ Matrix.Diagonal((EYE_R, EYE_R * 0.62, EYE_R * 0.95, 1.0))
             @ Matrix.Rotation(math.pi / 2, 4, "X"))  # kutub bola menghadap depan (-Y Blender)
        res = bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1.0, matrix=R)
        inv = R.inverted()
        for f in {f for v in res["verts"] for f in v.link_faces}:
            f.material_index = 0
            f.smooth = True
            for l in f.loops:
                lc = inv @ l.vert.co   # ruang bola satuan: muka depan di +Z lokal sebelum rotasi
                l[uvl].uv = (0.5 + lc.x * 0.5, 0.5 + lc.y * 0.5)
    # kumis: 2 kartu per sisi, keluar dari pipi ke samping-depan
    for s in (1, -1):
        for roll, yaw, dy in ((0.35, 0.25, 0.004), (-0.25, 0.45, -0.006)):
            base = Vector((s * 0.03, 0.176 + dy, 0.245))
            d = Vector((s * math.cos(yaw), -0.08, math.sin(yaw) * 0.6)).normalized()
            side = Vector((0, 1, 0)).cross(d).normalized()
            side = (side * math.cos(roll) + Vector((0, 1, 0)) * math.sin(roll)).normalized()
            L, Wd = 0.095, 0.014
            quad = [base - side * Wd / 2, base + d * L - side * Wd / 2,
                    base + d * L + side * Wd / 2, base + side * Wd / 2]
            vs = [bm.verts.new(b3(p - offset)) for p in quad]
            f = bm.faces.new(vs)
            f.material_index = 1
            f.smooth = True
            for l, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                l[uvl].uv = uv
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


# ---------------------------------------------------------------------------
# Material khusus kucing
# ---------------------------------------------------------------------------
def _cat_materials(mats, col_img, nrm_img, eye_img, whisk_img):
    from mp_materials import _hook_textures
    _hook_textures(mats["MP_mat_bulu_kucing"], col_img, nrm_img, 0.35)
    _hook_textures(mats["MP_mat_kucing_mata"], eye_img, None, 0.0)
    m = mats["MP_mat_kucing_kumis"]
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = whisk_img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    m.surface_render_method = "BLENDED"


def _join(objs):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    return objs[0]


def build_cat(mats, voxel_body=0.009, voxel_head=0.007, voxel_tail=0.006,
              tris_body=3900, tris_tail=1700, tris_head=2600):
    """Mengembalikan (mesh_badan, mesh_kepala). Kepala relatif pivot leher."""
    zero = Vector()
    body_me = _solidify(_metaball("MP_mb_badan", BODY, 0.006), voxel_body, 1, "MP_mesh_kucing_badan",
                         tris_body)
    tail_el = []
    S = tail_samples(40)  # rapat agar tabung ekor mulus (tidak bermanik)
    for i, p in enumerate(S):
        r = 0.024 - 0.009 * i / (len(S) - 1)
        tail_el.append(((p.x, max(p.y, r * 0.95), p.z), (r, r, r)))
    tail_me = _solidify(_metaball("MP_mb_ekor", tail_el, 0.004), voxel_tail, 1, "MP_tmp_ekor", tris_tail)
    head_me = _solidify(_metaball("MP_mb_kepala", HEAD, 0.005, NECK), voxel_head, 1,
                         "MP_mesh_kucing_kepala", tris_head)
    ear_me = _ear_mesh("MP_tmp_telinga", NECK)

    # perut rata tepat di lantai (Z Blender = Y Three)
    for me in (body_me, tail_me):
        for v in me.vertices:
            if v.co.z < 0.0:
                v.co.z = 0.0
    for me, part in ((body_me, 0), (tail_me, 1), (head_me, 2), (ear_me, 3)):
        _set_part(me, part)
        me.materials.clear()
        me.materials.append(mats["MP_mat_bulu_kucing"])

    body = _link(bpy.data.objects.new("MP_tmp_badan", body_me))
    tail = _link(bpy.data.objects.new("MP_tmp_ekor", tail_me))
    head = _link(bpy.data.objects.new("MP_tmp_kepala", head_me))
    ear = _link(bpy.data.objects.new("MP_tmp_telinga", ear_me))
    body = _join([body, tail])
    head = _join([head, ear])
    for ob in (body, head):
        for p in ob.data.polygons:
            p.use_smooth = True

    # unwrap bersama: satu atlas untuk badan dan kepala
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    body.select_set(True)
    head.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004,
                             area_weight=0.0, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")

    col_img, nrm_img = bake_coat([(body.data, zero), (head.data, NECK)])
    _cat_materials(mats, col_img, nrm_img, eye_texture(), whisker_texture())

    ew_me = _eyes_whiskers_mesh("MP_tmp_mata", NECK)
    ew_me.materials.append(mats["MP_mat_kucing_mata"])
    ew_me.materials.append(mats["MP_mat_kucing_kumis"])
    ew = _link(bpy.data.objects.new("MP_tmp_mata", ew_me))
    head = _join([head, ew])

    out = []
    for ob, name in ((body, "MP_mesh_kucing_badan"), (head, "MP_mesh_kucing_kepala")):
        me = ob.data
        if "mp_part" in me.attributes:
            me.attributes.remove(me.attributes["mp_part"])
        me.name = name
        bpy.data.objects.remove(ob)
        out.append(me)
    return out[0], out[1]
