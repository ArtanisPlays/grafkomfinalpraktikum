"""Generator tekstur prosedural paket 4 (numpy, deterministik per seed).

Semua tekstur tileable, disimpan sebagai JPG ke folder sementara lalu
di-pack ke dalam .blend (dan ikut tertanam di .glb). Ukuran maks 2048 px.
Konvensi: baris = V, kolom = U. Untuk kayu, serat berjalan sepanjang U.
"""

import os
import tempfile

import bpy
import numpy as np

TMP = os.path.join(tempfile.gettempdir(), "mp_mebel_tex")


# ---------------------------------------------------------------------------
# Noise dasar
# ---------------------------------------------------------------------------
def _smooth(t):
    return t * t * (3 - 2 * t)


def value_noise(h, w, cy, cx, rng):
    """Value noise tileable dengan grid sel cy x cx, hasil [0, 1]."""
    g = rng.random((cy, cx))
    ys = np.arange(h) / h * cy
    xs = np.arange(w) / w * cx
    y0 = np.floor(ys).astype(int)
    x0 = np.floor(xs).astype(int)
    ty = _smooth(ys - y0)[:, None]
    tx = _smooth(xs - x0)[None, :]
    y1, x1 = (y0 + 1) % cy, (x0 + 1) % cx
    y0, x0 = y0 % cy, x0 % cx
    a = g[np.ix_(y0, x0)]
    b = g[np.ix_(y0, x1)]
    c = g[np.ix_(y1, x0)]
    d = g[np.ix_(y1, x1)]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty


def fbm(h, w, cy, cx, rng, octaves=4, gain=0.5):
    out = np.zeros((h, w))
    amp, tot = 1.0, 0.0
    for _ in range(octaves):
        out += amp * value_noise(h, w, cy, cx, rng)
        tot += amp
        amp *= gain
        cy, cx = cy * 2, cx * 2
    return out / tot


def blur(a, r=1):
    """Box blur tileable."""
    out = a.copy()
    for _ in range(r):
        out = (out + np.roll(out, 1, 0) + np.roll(out, -1, 0)
               + np.roll(out, 1, 1) + np.roll(out, -1, 1)) / 5.0
    return out


def blobs(h, w, rng, n, rmin, rmax, aspect=(0.6, 1.4)):
    """Bercak gaussian tileable (noda), hasil [0, 1]."""
    m = np.zeros((h, w))
    yy, xx = np.mgrid[0:h, 0:w]
    for _ in range(n):
        cy, cx = rng.random() * h, rng.random() * w
        r = rmin + rng.random() * (rmax - rmin)
        ax = rng.uniform(*aspect)
        dy = (yy - cy + h / 2) % h - h / 2
        dx = (xx - cx + w / 2) % w - w / 2
        m = np.maximum(m, np.exp(-((dx / (r * ax)) ** 2 + (dy / r) ** 2)) * rng.uniform(0.5, 1.0))
    return m


def rings(h, w, rng, n, rmin, rmax, width):
    """Bekas gelas basah (cincin) tileable."""
    m = np.zeros((h, w))
    yy, xx = np.mgrid[0:h, 0:w]
    for _ in range(n):
        cy, cx = rng.random() * h, rng.random() * w
        r = rmin + rng.random() * (rmax - rmin)
        dy = (yy - cy + h / 2) % h - h / 2
        dx = (xx - cx + w / 2) % w - w / 2
        d = np.sqrt(dx * dx + dy * dy)
        gap = (np.arctan2(dy, dx) + rng.random() * 6.28) % 6.28 > rng.uniform(0.6, 2.0)
        m = np.maximum(m, np.exp(-((d - r) / width) ** 2) * gap * rng.uniform(0.4, 0.9))
    return m


def scratches(h, w, rng, n, lmin, lmax, angle=None, spread=0.25):
    """Goresan tipis tileable, hasil [0, 1]."""
    m = np.zeros((h, w))
    for _ in range(n):
        y, x = rng.random() * h, rng.random() * w
        a = (angle if angle is not None else rng.random() * np.pi) + rng.normal(0, spread)
        L = rng.uniform(lmin, lmax)
        t = np.linspace(0, L, int(L * 1.5) + 2)
        curve = rng.normal(0, 0.002)
        ys = (y + np.sin(a + curve * t) * t).astype(int) % h
        xs = (x + np.cos(a + curve * t) * t).astype(int) % w
        m[ys, xs] = np.maximum(m[ys, xs], rng.uniform(0.4, 1.0))
    return np.clip(blur(m, 1) * 2.2, 0, 1)


def normal_from_height(hgt, strength):
    dx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * strength
    dy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * strength
    n = np.dstack([-dx, dy, np.ones_like(hgt)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 0.5 + 0.5


def hexrgb(h):
    return np.array([(h >> 16) & 255, (h >> 8) & 255, h & 255], dtype=float) / 255.0


# ---------------------------------------------------------------------------
# Simpan ke bpy.data.images (JPG, di-pack)
# ---------------------------------------------------------------------------
def to_image(name, rgb, non_color=False, quality=90):
    """rgb: array (h, w, 3) dalam [0, 1], baris 0 = atas gambar."""
    os.makedirs(TMP, exist_ok=True)
    h, w, _ = rgb.shape
    rgba = np.dstack([np.clip(rgb, 0, 1), np.ones((h, w))])
    rgba = rgba[::-1]  # Blender: baris 0 = bawah
    img = bpy.data.images.new(name, w, h, alpha=False)
    img.pixels.foreach_set(rgba.astype(np.float32).ravel())
    path = os.path.join(TMP, name + ".jpg")
    img.filepath_raw = path
    img.file_format = "JPEG"
    img.save(filepath=path, quality=quality)
    bpy.data.images.remove(img)
    img = bpy.data.images.load(path)
    img.name = name
    img.pack()
    if non_color:
        img.colorspace_settings.name = "Non-Color"
    return img


# ---------------------------------------------------------------------------
# Tekstur meja
# ---------------------------------------------------------------------------
def wood_dark(seed=401, h=1024, w=2048):
    """Kayu gelap lesehan/bangku: serat, pori, keausan, noda, bekas gelas, goresan.

    Tile 2,0 m (U, serat) x 0,5 m (V).
    """
    rng = np.random.default_rng(seed)
    v = (np.arange(h) / h)[:, None]
    # serat tidak teratur: frekuensi rendah + warp kuat, lebar pita bervariasi
    warp = fbm(h, w, 5, 2, rng, 4) * 5.0 + fbm(h, w, 20, 3, rng, 3) * 0.9
    ring = v * 20 + warp
    bands = 0.5 + 0.5 * np.sin(2 * np.pi * ring)
    bands = bands ** 3.0 * (0.6 + 0.8 * fbm(h, w, 8, 2, rng, 2))
    fibers = fbm(h, w, 256, 8, rng, 3)                # serat halus memanjang
    pores = value_noise(h, w, 512, 192, rng) > 0.86   # pori kecil
    tone = fbm(h, w, 4, 2, rng, 3)                    # variasi warna papan

    base = hexrgb(0x5C402C)
    dark = base * 0.55
    light = base * 1.12
    k = (bands * 0.4 + (fibers - 0.5) * 0.35 + (tone - 0.5) * 0.7)[..., None]
    col = dark + (light - dark) * np.clip(k + 0.35, 0, 1)
    col *= (1 - pores[..., None] * 0.25)

    # keausan: pernis hilang, warna lebih pucat dan kusam
    wear = np.clip((fbm(h, w, 6, 6, rng, 4) - 0.56) * 5, 0, 1) * 0.55
    faded = col * 0.8 + hexrgb(0x8A6A50) * 0.2
    col = col * (1 - wear[..., None]) + faded * 1.08 * wear[..., None]

    # noda gelap (minyak, kuah) dan bekas gelas
    stains = blobs(h, w, rng, 9, 8, 40)
    col *= (1 - stains[..., None] * 0.35)
    cup = rings(h, w, rng, 4, 28, 46, 2.2)
    col *= (1 - cup[..., None] * 0.28)

    # goresan pucat, kebanyakan searah serat
    scr = scratches(h, w, rng, 45, 15, 140, angle=0.0, spread=0.3)
    scr = np.maximum(scr, scratches(h, w, rng, 14, 10, 50))
    col = col * (1 - scr[..., None] * 0.22) + hexrgb(0x9A7A60) * scr[..., None] * 0.22

    height = bands * 0.15 + fibers * 0.35 - pores * 0.3 - scr * 0.35
    nrm = normal_from_height(blur(height, 1), 1.3)
    return to_image("MP_tex_kayu_gelap_col", col), to_image("MP_tex_kayu_gelap_nrm", nrm, True, 92)


def laminate_white(seed=811, n=1024):
    """Laminasi putih meja kantin: noda teh, kotor tipis, goresan halus. Tile 1,2 m."""
    rng = np.random.default_rng(seed)
    base = hexrgb(0xE9ECEF)
    mott = (fbm(n, n, 8, 8, rng, 5) - 0.5) * 0.05
    col = np.ones((n, n, 3)) * base + mott[..., None]
    grime = np.clip((fbm(n, n, 5, 5, rng, 4) - 0.5) * 3, 0, 1) * 0.06
    col -= grime[..., None] * np.array([0.8, 0.85, 1.0])
    tea = blobs(n, n, rng, 6, 6, 22)
    col = col * (1 - tea[..., None] * 0.16) + hexrgb(0xC9A66B) * tea[..., None] * 0.16
    cup = rings(n, n, rng, 5, 22, 36, 1.6)
    col = col * (1 - cup[..., None] * 0.12) + hexrgb(0xB89A6A) * cup[..., None] * 0.12
    scr = scratches(n, n, rng, 220, 10, 120)
    col -= scr[..., None] * 0.07
    nrm = normal_from_height(-scr * 0.8, 1.2)
    return to_image("MP_tex_laminasi_col", col), to_image("MP_tex_laminasi_nrm", nrm, True, 92)


def painted_steel_white(seed=907, n=512):
    """Rangka baja cat putih: cat terkelupas, karat titik, kusam. Tile 0,4 m."""
    rng = np.random.default_rng(seed)
    base = hexrgb(0xE4E6E3)
    mott = (fbm(n, n, 6, 6, rng, 4) - 0.5) * 0.06
    col = np.ones((n, n, 3)) * base + mott[..., None]
    grime = np.clip((fbm(n, n, 4, 4, rng, 4) - 0.45) * 2.5, 0, 1) * 0.1
    col -= grime[..., None] * np.array([0.7, 0.75, 0.85])
    # cat terkelupas kecil: tepi tidak rata, warna baja kusam, sesekali karat
    edge = fbm(n, n, 64, 64, rng, 2)
    chips = np.clip((blobs(n, n, rng, 12, 1.5, 4, aspect=(0.5, 2.5)) * (0.6 + edge) - 0.5) * 6, 0, 1)
    rust = np.clip((blobs(n, n, rng, 4, 1.0, 3) * (0.6 + edge) - 0.55) * 6, 0, 1)
    col = col * (1 - chips[..., None] * 0.75) + hexrgb(0x9A9CA0) * chips[..., None] * 0.75
    col = col * (1 - rust[..., None] * 0.6) + hexrgb(0x8A5A3E) * rust[..., None] * 0.6
    height = -(blur(chips, 1) * 0.8)
    nrm = normal_from_height(height, 2.0)
    return to_image("MP_tex_baja_putih_col", col), to_image("MP_tex_baja_putih_nrm", nrm, True, 92)


# ---------------------------------------------------------------------------
# Tekstur printing station dan lemari display
# ---------------------------------------------------------------------------
def white_grime(seed=1201, n=1024):
    """Badan kabinet putih: kusam, bekas tangan, lecet. Tile 1,0 m."""
    rng = np.random.default_rng(seed)
    base = hexrgb(0xECEEEA)
    col = np.ones((n, n, 3)) * base + ((fbm(n, n, 8, 8, rng, 5) - 0.5) * 0.04)[..., None]
    grime = np.clip((fbm(n, n, 4, 4, rng, 4) - 0.5) * 3, 0, 1) * 0.08
    col -= grime[..., None] * np.array([0.75, 0.8, 0.95])
    prints = blobs(n, n, rng, 10, 6, 16) * 0.05  # bekas tangan
    col -= prints[..., None] * np.array([0.8, 0.85, 1.0])
    scr = scratches(n, n, rng, 120, 8, 70)
    col -= scr[..., None] * 0.06
    nrm = normal_from_height(-scr * 0.6, 1.0)
    return to_image("MP_tex_kabinet_putih_col", col), to_image("MP_tex_kabinet_putih_nrm", nrm, True, 92)


def plywood_light(seed=501, h=512, w=1024):
    """Kayu lapis terang (port buildPlywoodTexture materials.js). Tile 1,2 x 0,6 m."""
    rng = np.random.default_rng(seed)
    u = (np.arange(w) / w)[None, :]
    # figur rotary-cut lebih halus daripada kode asli (warp 7 tampak berpusar di 3 m)
    warp = fbm(h, w, 2, 3, rng, 3) * 2.2 + fbm(h, w, 6, 3, rng, 2) * 0.5
    bands = np.sin((u * 9 + warp) * np.pi * 2) * 0.5 + 0.5
    pores = fbm(h, w, 180, 12, rng, 2)
    k = 0.86 + bands * 0.14 + (pores - 0.5) * 0.14
    dirty = fbm(h, w, 3, 3, rng, 3)
    col = np.dstack([186 / 255 * k * (0.88 + dirty * 0.2),
                     136 / 255 * k * (0.86 + dirty * 0.2),
                     88 / 255 * k * (0.84 + dirty * 0.2)])
    return to_image("MP_tex_kayu_lapis_col", col), None


# ---------------------------------------------------------------------------
# Tekstur tanaman (u = lebar daun, v = panjang daun; v = 0 pangkal)
# ---------------------------------------------------------------------------
def snake_leaf(seed=1301, h=1024, w=256):
    """Lidah mertua (Sansevieria laurentii): hijau tua, pita melintang
    keperakan bergelombang, tepi kuning, pangkal pucat."""
    rng = np.random.default_rng(seed)
    v = 1 - (np.arange(h) / h)[:, None]          # baris 0 gambar = ujung daun
    u = (np.arange(w) / w)[None, :]
    # pita melintang zig-zag halus (bukan pola marmer)
    warp = fbm(h, w, 32, 6, rng, 3) * 0.5
    zig = np.abs(((u * 7 + fbm(h, w, 8, 2, rng, 2)) % 1.0) - 0.5) * 0.12
    bands = 0.5 + 0.5 * np.sin(2 * np.pi * (v * 42 + warp + zig))
    bands = np.clip((bands - 0.6) * 4.0, 0, 1) * (0.5 + 0.5 * fbm(h, w, 24, 4, rng, 2))
    dark, light = hexrgb(0x1E4523), hexrgb(0x7C9A6A)
    col = dark + (light - dark) * bands[..., None] * 0.5
    col *= (0.9 + 0.2 * fbm(h, w, 64, 8, rng, 3))[..., None]
    edge = np.clip((np.abs(u - 0.5) - 0.39) * 30, 0, 1)
    edge = np.broadcast_to(edge, (h, w))
    col = col * (1 - edge[..., None]) + hexrgb(0xC6BB45) * edge[..., None]
    base = np.clip((0.08 - v) * 20, 0, 1)
    col = col * (1 - base[..., None] * 0.6) + hexrgb(0xB9B48A) * base[..., None] * 0.6
    tip = np.clip((v - 0.97) * 40, 0, 1)            # ujung sedikit kering
    col = col * (1 - tip[..., None] * 0.7) + hexrgb(0x8A7A52) * tip[..., None] * 0.7
    spots = blobs(h, w, rng, 5, 3, 8) * 0.35        # bekas luka kecil
    col = col * (1 - spots[..., None]) + hexrgb(0xA29A6E) * spots[..., None]
    height = bands * 0.3 - np.broadcast_to(np.abs(u - 0.5), (h, w)) * 0.4
    nrm = normal_from_height(height, 1.5)
    return to_image("MP_tex_lidah_mertua_col", col), to_image("MP_tex_lidah_mertua_nrm", nrm, True, 92)


def dracaena_leaf(seed=1401, h=512, w=512):
    """Dua varian daun Dracaena berdampingan (u 0..0.5 gelap, 0.5..1 bertepi
    kuning). Tulang daun pucat, urat sejajar, ujung kecokelatan."""
    rng = np.random.default_rng(seed)
    v = 1 - (np.arange(h) / h)[:, None]
    out = np.zeros((h, w, 3))
    half = w // 2
    for k in range(2):
        uu = (np.arange(half) / half)[None, :]
        dark = hexrgb(0x24501F) if k == 0 else hexrgb(0x3E7A2C)
        light = hexrgb(0x4F8A35) if k == 0 else hexrgb(0x6FA040)
        g = np.clip(1 - np.abs(uu - 0.5) * 2, 0, 1)
        col = dark + (light - dark) * (g ** 0.7)[..., None] * np.ones((h, 1, 1))
        veins = 0.5 + 0.5 * np.sin(uu * np.pi * 2 * 14)
        col *= (0.94 + 0.06 * veins)[..., None]
        mid = np.clip(1 - np.abs(uu - 0.5) * 40, 0, 1)
        col = col * (1 - mid[..., None] * 0.5) + hexrgb(0xA9C27A) * mid[..., None] * 0.5
        if k == 1:
            edge = np.clip((np.abs(uu - 0.5) - 0.38) * 25, 0, 1)
            col = col * (1 - edge[..., None]) + hexrgb(0xD2C14E) * edge[..., None]
        col = col * (0.92 + 0.16 * fbm(h, half, 8, 4, rng, 3))[..., None]
        tip = np.clip((v - 0.93) * 18, 0, 1) * (0.6 + 0.4 * fbm(h, half, 8, 8, rng, 2))
        col = col * (1 - tip[..., None] * 0.8) + hexrgb(0x8C6B3E) * tip[..., None] * 0.8
        out[:, k * half:(k + 1) * half] = col
    height = np.zeros((h, w))
    return to_image("MP_tex_dracaena_col", out), None
