"""Tekstur tulisan (papan, layar, panel) dirender di Blender.

Meniru API canvas 2D yang dipakai props.js / materials.js: setiap gambar
disusun dari persegi, lingkaran, dan objek teks (font Arial dari Windows,
cadangannya font bawaan Blender) di scene sementara, lalu dirender dengan
Workbench FLAT + view transform Standard sehingga warnanya sama dengan hex.
Hasil render diberi sedikit kotoran/pudar (numpy) lalu disimpan sebagai JPG.

Bila nanti ada foto asli papan di blender/referensi/, foto itu yang dipakai
(lihat PHOTO_OVERRIDES di bawah).
"""

import math
import os

import bpy
import numpy as np

import mp_textures as T

HERE = os.path.dirname(os.path.abspath(__file__))
REF_DIR = os.path.normpath(os.path.join(HERE, "..", "..", "referensi"))
FONT_DIR = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")

# nama tekstur -> nama file foto (sudah dipotong dan diluruskan) di blender/referensi/
PHOTO_OVERRIDES = {
    "MP_tex_papan_biru": "papan_biru.jpg",
    "MP_tex_perhatian_atas": "perhatian_atas.jpg",
    "MP_tex_perhatian_bawah": "perhatian_bawah.jpg",
    "MP_tex_ps_layar": "printing_layar.jpg",
    "MP_tex_ps_panel": "printing_panel.jpg",
    "MP_tex_ps_bawah": "printing_bawah.jpg",
    "MP_tex_ps_header": "printing_header.jpg",
}

_fonts = {}


def _font(bold=True, weight=None):
    key = "bold" if bold else "regular"
    if key in _fonts:
        return _fonts[key]
    path = os.path.join(FONT_DIR, "arialbd.ttf" if bold else "arial.ttf")
    f = bpy.data.fonts.load(path, check_existing=True) if os.path.exists(path) else None
    _fonts[key] = f
    return f


def _lin(hexstr):
    h = int(hexstr.lstrip("#"), 16)
    from mp_materials import hex_rgba
    return hex_rgba(h)


class Canvas:
    """Kanvas berkoordinat piksel (x ke kanan, y ke bawah), dirender Workbench."""

    def __init__(self, w, h, scale=2.0):
        self.w, self.h, self.s = w, h, scale
        self.sc = bpy.data.scenes.new("MP_tmp_canvas")
        self.z = 0.0
        self.mats = {}
        cam = bpy.data.cameras.new("MP_tmp_cam")
        cam.type = "ORTHO"
        cam.ortho_scale = max(w, h)
        co = bpy.data.objects.new("MP_tmp_cam", cam)
        co.location = (w / 2, -h / 2, 50)
        self.sc.collection.objects.link(co)
        self.sc.camera = co
        r = self.sc.render
        r.engine = "BLENDER_WORKBENCH"
        r.resolution_x, r.resolution_y = int(w * scale), int(h * scale)
        r.resolution_percentage = 100
        r.image_settings.file_format = "PNG"
        r.film_transparent = False
        d = self.sc.display.shading
        d.light = "FLAT"
        d.color_type = "MATERIAL"
        d.show_shadows = d.show_cavity = d.show_object_outline = False
        d.show_specular_highlight = False
        self.sc.view_settings.view_transform = "Standard"
        self.sc.view_settings.look = "None"
        self.sc.display_settings.display_device = "sRGB"

    # -- util --------------------------------------------------------------
    def _mat(self, color):
        if color not in self.mats:
            m = bpy.data.materials.new("MP_tmp_" + color)
            m.diffuse_color = _lin(color)
            self.mats[color] = m
        return self.mats[color]

    def _link(self, ob, color):
        self.z += 0.01
        ob.location.z = self.z
        ob.data.materials.append(self._mat(color))
        self.sc.collection.objects.link(ob)
        return ob

    def _mesh_ob(self, verts, faces):
        me = bpy.data.meshes.new("MP_tmp_m")
        me.from_pydata([(x, -y, 0) for x, y in verts], [], faces)
        return bpy.data.objects.new("MP_tmp_o", me)

    # -- primitif ----------------------------------------------------------
    def rect(self, x, y, w, h, color):
        ob = self._mesh_ob([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], [(0, 3, 2, 1)])
        return self._link(ob, color)

    def stroke_rect(self, x, y, w, h, lw, color):
        hw = lw / 2
        self.rect(x - hw, y - hw, w + lw, lw, color)
        self.rect(x - hw, y + h - hw, w + lw, lw, color)
        self.rect(x - hw, y - hw, lw, h + lw, color)
        self.rect(x + w - hw, y - hw, lw, h + lw, color)

    def hline(self, x1, x2, y, lw, color):
        self.rect(x1, y - lw / 2, x2 - x1, lw, color)

    def circle(self, cx, cy, r, color, ring=None, seg=48):
        if ring is None:
            vs = [(cx, cy)] + [(cx + r * math.cos(a), cy + r * math.sin(a))
                               for a in np.linspace(0, 2 * math.pi, seg, endpoint=False)]
            fs = [(0, 1 + (i + 1) % seg, 1 + i) for i in range(seg)]
        else:
            ri, ro = r - ring / 2, r + ring / 2
            vs = []
            for a in np.linspace(0, 2 * math.pi, seg, endpoint=False):
                vs += [(cx + ri * math.cos(a), cy + ri * math.sin(a)),
                       (cx + ro * math.cos(a), cy + ro * math.sin(a))]
            fs = [(2 * i, 2 * ((i + 1) % seg), 2 * ((i + 1) % seg) + 1, 2 * i + 1) for i in range(seg)]
        return self._link(self._mesh_ob(vs, fs), color)

    def hgradient(self, x, y, w, h, c0, c1, steps=48):
        a, b = T.hexrgb(int(c0[1:], 16)), T.hexrgb(int(c1[1:], 16))
        sw = w / steps
        for i in range(steps):
            c = a + (b - a) * (i + 0.5) / steps
            col = "#%02x%02x%02x" % tuple(int(round(v * 255)) for v in c)
            self.rect(x + i * sw, y, sw + 0.6, h, col)

    def text(self, s, x, y, size, color, align="left", bold=True, baseline="alphabetic",
             max_width=None):
        cu = bpy.data.curves.new("MP_tmp_t", "FONT")
        cu.body = s
        f = _font(bold)
        if f is not None:
            cu.font = f
        cu.size = size
        cu.align_x = {"left": "LEFT", "center": "CENTER", "right": "RIGHT"}[align]
        cu.align_y = "TOP_BASELINE"
        ob = bpy.data.objects.new("MP_tmp_t", cu)
        by = y + (size * 0.35 if baseline == "middle" else 0.0)
        ob.location = (x, -by, 0)
        self._link(ob, color)
        if max_width:
            self.sc.view_layers[0].update()
            # ukur lebar teks dari bounding box kurva
            xs = [v[0] for v in ob.bound_box]
            width = (max(xs) - min(xs)) if xs else 0
            if width > max_width > 0:
                k = max_width / width
                ob.scale = (k, k, 1)
                ob.location.y = -(y + (size * k * 0.35 if baseline == "middle" else 0.0))
        return ob

    # -- render ------------------------------------------------------------
    def render(self):
        path = os.path.join(T.TMP, "canvas_render.png")
        os.makedirs(T.TMP, exist_ok=True)
        self.sc.render.filepath = path
        win_scene = bpy.context.window.scene if bpy.context.window else None
        with bpy.context.temp_override(scene=self.sc):
            bpy.ops.render.render(write_still=True, scene=self.sc.name)
        img = bpy.data.images.load(path, check_existing=False)
        w, h = img.size
        arr = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]
        bpy.data.images.remove(img)
        self.cleanup()
        if win_scene is not None:
            bpy.context.window.scene = win_scene
        return arr.astype(float)

    def cleanup(self):
        for ob in list(self.sc.collection.objects):
            data = ob.data
            bpy.data.objects.remove(ob)
            if isinstance(data, bpy.types.Mesh):
                bpy.data.meshes.remove(data)
            elif isinstance(data, bpy.types.Curve):
                bpy.data.curves.remove(data)
            elif isinstance(data, bpy.types.Camera):
                bpy.data.cameras.remove(data)
        for m in self.mats.values():
            bpy.data.materials.remove(m)
        bpy.data.scenes.remove(self.sc)


# ---------------------------------------------------------------------------
# Pelapukan ringan (papan dipasang bertahun-tahun di area makan)
# ---------------------------------------------------------------------------
def weather(arr, seed, fade=0.06, grime=0.10, scratch=0.10, edge=0.10):
    h, w, _ = arr.shape
    rng = np.random.default_rng(seed)
    out = arr * (1 - fade) + fade * np.array([0.95, 0.94, 0.9])  # pudar matahari
    g = np.clip((T.fbm(h, w, 4, 6, rng, 4) - 0.45) * 2.5, 0, 1) * grime
    out *= (1 - g[..., None] * np.array([0.7, 0.75, 0.9]))
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.minimum(np.minimum(xx, w - 1 - xx) / w, np.minimum(yy, h - 1 - yy) / h)
    out *= (1 - edge * np.exp(-d / 0.03))[..., None]  # kotor di tepi
    sc = T.scratches(h, w, rng, int(40 * w / 1024), 8, 90)
    out = out * (1 - sc[..., None] * scratch) + sc[..., None] * scratch * 0.85
    return np.clip(out, 0, 1)


def _photo_or(name, fn):
    fname = PHOTO_OVERRIDES.get(name)
    if fname and os.path.exists(os.path.join(REF_DIR, fname)):
        img = bpy.data.images.load(os.path.join(REF_DIR, fname))
        img.name = name
        img.pack()
        print(f"[MP] {name}: memakai foto {fname}")
        return img
    return fn()


# ---------------------------------------------------------------------------
# Definisi tekstur (koordinat = kanvas props.js, dirender 2x)
# ---------------------------------------------------------------------------
def sign_texture(width, height, bg, border, title_color, text_color, title, subtitle="",
                 lines=(), s=2.0):
    """Port createSignTexture() materials.js, dengan teks dipaskan ke lebar kanvas."""
    c = Canvas(width, height, s)
    c.rect(0, 0, width, height, bg)
    if border:
        lw = max(6, round(height * 0.04))
        c.stroke_rect(8, 8, width - 16, height - 16, lw, border)
    mw = width - 2 * (8 + max(6, round(height * 0.04))) - 16
    if title:
        c.text(title, width / 2, height * (0.25 if (subtitle or lines) else 0.5),
               round(height * 0.22), title_color, "center", baseline="middle", max_width=mw)
    if subtitle:
        c.text(subtitle, width / 2, height * 0.45, round(height * 0.11), text_color, "center",
               baseline="middle", max_width=mw)
    if lines:
        start = height * (0.62 if subtitle else 0.5)
        step = (height * 0.34) / max(1, len(lines))
        for i, ln in enumerate(lines):
            c.text(ln, width / 2, start + i * step, round(height * 0.09), text_color, "center",
                   baseline="middle", max_width=mw)
    return c.render()


def tex_papan_biru():
    def make():
        arr = sign_texture(512, 384, "#1d4f91", "#3b2314", "#facc15", "#facc15",
                           "DILARANG MEMBAWA", "MAKANAN/MINUMAN DI", ["ARENA BELAJAR"])
        return T.to_image("MP_tex_papan_biru", weather(arr, 31, grime=0.12))
    return _photo_or("MP_tex_papan_biru", make)


def tex_ps_header():
    def make():
        # subtitle kode asli memakai warna teks bawaan #1f2937 (nyaris tak terlihat
        # di latar #0f172a); di sini dibuat abu terang agar terbaca
        w, h = 512, 96
        c = Canvas(w, h)
        c.rect(0, 0, w, h, "#0f172a")
        c.text("PRINTING STATION", w / 2, h * 0.4, 30, "#facc15", "center", baseline="middle",
               max_width=w - 40)
        c.text("PRINTBOX", w / 2, h * 0.76, 14, "#cbd5e1", "center", baseline="middle")
        arr = c.render()
        return T.to_image("MP_tex_ps_header", weather(arr, 32, fade=0.02, grime=0.05, scratch=0.02))
    return _photo_or("MP_tex_ps_header", make)


def tex_ps_layar():
    def make():
        w, h = 512, 320
        c = Canvas(w, h)
        c.rect(0, 0, w, h, "#e0f2fe")
        c.hgradient(0, 0, w, 108, "#1d4ed8", "#0284c7")
        c.text("PRINTBOX ONLINE", 18, 28, 20, "#facc15")
        c.text("BUSINESS DEVELOPMENT", 18, 62, 26, "#ffffff", max_width=300)
        c.text("- ADVERTISING -", 18, 88, 18, "#fde047")
        c.rect(w - 175, 10, 162, 32, "#0f172a")
        c.text("SISA KERTAS : 119", w - 166, 31, 15, "#ffffff", max_width=146)
        cols = [(14, 210, "JOB DESCRIPTION", "#ffffff", "#2563eb"),
                (234, 128, "REQUIREMENTS", "#fef9c3", "#ca8a04"),
                (372, 126, "WHY JOIN US?", "#ffffff", "#1d4ed8")]
        for x, cw, title, bg, head in cols:
            c.rect(x, 122, cw, 184, bg)
            c.rect(x, 122, cw, 26, head)
            c.text(title, x + 8, 139, 12, "#ffffff", max_width=cw - 14)
            for ln in range(7):
                c.rect(x + 10, 160 + ln * 18, cw - 24, 6, "#475569")
        arr = c.render()
        # layar: sedikit debu dan pantulan, tanpa pudar
        return T.to_image("MP_tex_ps_layar", weather(arr, 33, fade=0.0, grime=0.05, scratch=0.03, edge=0.04))
    return _photo_or("MP_tex_ps_layar", make)


def tex_ps_panel():
    def make():
        w, h = 512, 256
        c = Canvas(w, h)
        c.rect(0, 0, w, h, "#0ea5e9")
        c.rect(20, 16, 250, 145, "#f1f5f9")
        c.text("CARA MENGGUNAKAN", 55, 36, 15, "#0f172a")
        for i, t in enumerate(["1. Akses Platform Printbox", "2. Upload & Atur Dokumen",
                               "3. Pembayaran QRIS / E-Wallet", "4. Scan QR & Cetak"]):
            c.text(t, 30, 62 + i * 26, 13, "#0f172a", bold=False, max_width=232)
        c.rect(295, 16, 190, 145, "#1e293b")
        c.rect(345, 52, 90, 72, "#38bdf8")
        c.rect(20, 174, 465, 64, "#0f172a")
        c.text("CASHLESS PAYMENT  |  QRIS  |  e-Wallet", 42, 214, 20, "#ffffff", max_width=425)
        arr = c.render()
        return T.to_image("MP_tex_ps_panel", weather(arr, 34, grime=0.14, scratch=0.12))
    return _photo_or("MP_tex_ps_panel", make)


def tex_ps_bawah():
    def make():
        w, h = 512, 256
        c = Canvas(w, h)
        c.rect(0, 0, w, h, "#e2e8f0")
        c.rect(0, 18, w, 130, "#1e3a8a")
        c.text("PRINTER INI MENGGUNAKAN", 26, 46, 16, "#ffffff")
        c.text("SIDU", 32, 108, 56, "#ffffff")
        c.text("100% INDONESIA", 32, 134, 16, "#ffffff")
        c.rect(280, 34, 96, 100, "#991b1b")
        c.text("SiDU", 304, 72, 20, "#fbbf24")
        c.rect(96, 172, 320, 56, "#111827")
        arr = c.render()
        return T.to_image("MP_tex_ps_bawah", weather(arr, 35, grime=0.18, scratch=0.15))
    return _photo_or("MP_tex_ps_bawah", make)


def _perhatian(variant):
    w, h = 512, 320
    c = Canvas(w, h)
    c.rect(0, 0, w, h, "#dfb426")
    c.stroke_rect(8, 8, w - 16, h - 16, 8, "#18181b")
    if variant == "upper":
        c.text("PERHATIAN", w / 2, 54, 44, "#111827", "center")
        c.hline(12, w - 12, 74, 8, "#18181b")
        items = [(34, 118, ("Asrama Kita Harus", "Bersih dan Sehat"), "#111827"),
                 (268, 118, ("Dilarang Berbuat", "ASUSILA/PACARAN"), "#b91c1c"),
                 (34, 222, ("Dilarang Masuk", "Kecuali Penghuni"), "#b91c1c"),
                 (268, 222, ("Orang Mencurigakan", "Hubungi Asrama"), "#111827")]
        for x, y, (l1, l2), col in items:
            c.circle(x + 22, y + 20, 20, "#18181b")
            c.text("!", x + 22, y + 27, 20, "#dfb426", "center")
            c.text(l1, x + 52, y + 14, 17, col, max_width=w / 2 - 70)
            c.text(l2, x + 52, y + 36, 17, col, max_width=w / 2 - 70)
    else:
        c.rect(8, 8, w - 16, 68, "#18181b")
        c.text("PERHATIAN", w / 2, 56, 44, "#dfb426", "center")
        rows = ["Jam Kunjung Mulai Pukul 09.00 WIB - 22.00 WIB",
                "Buanglah Sampah pada Tempatnya", "Bebaskan Dirimu dari Asap Rokok"]
        for i, t in enumerate(rows):
            y = 112 + i * 72
            if i > 0:
                c.hline(12, w - 12, y - 34, 4, "#18181b")
            c.circle(54, y + 2, 20, "#18181b", ring=4)
            c.text(t, 90, y + 8, 18, "#111827", max_width=w - 110)
    return c.render()


def tex_perhatian_atas():
    return _photo_or("MP_tex_perhatian_atas", lambda: T.to_image(
        "MP_tex_perhatian_atas", weather(_perhatian("upper"), 36, grime=0.14)))


def tex_perhatian_bawah():
    return _photo_or("MP_tex_perhatian_bawah", lambda: T.to_image(
        "MP_tex_perhatian_bawah", weather(_perhatian("lower"), 37, grime=0.14)))


# ---------------------------------------------------------------------------
# Aksesori meja
# ---------------------------------------------------------------------------
def tex_laptop_layar():
    """Layar laptop belajar: desktop biru (warna kode asli #3b82f6) dengan
    jendela dokumen dan editor kode."""
    def make():
        w, h = 512, 320
        c = Canvas(w, h)
        c.hgradient(0, 0, w, h, "#2563eb", "#60a5fa")
        c.rect(0, h - 22, w, 22, "#0f172a")                    # taskbar
        for i in range(6):
            c.rect(14 + i * 26, h - 17, 16, 12, ["#38bdf8", "#facc15", "#22c55e",
                                                 "#f97316", "#e2e8f0", "#a78bfa"][i])
        c.text("10.42", w - 46, h - 7, 11, "#e2e8f0", bold=False)
        # jendela dokumen (catatan kuliah)
        c.rect(24, 20, 270, 262, "#f8fafc")
        c.rect(24, 20, 270, 20, "#1d4ed8")
        c.text("Catatan Grafkom - Transformasi 3D", 32, 34, 10, "#ffffff", max_width=250)
        c.text("Matriks Rotasi", 36, 62, 13, "#0f172a")
        for i in range(10):
            c.rect(36, 74 + i * 18, 236 - (i * 37) % 90, 5, "#94a3b8")
        c.rect(36, 254, 110, 18, "#dbeafe")
        # jendela editor kode
        c.rect(306, 52, 186, 200, "#1e293b")
        c.rect(306, 52, 186, 18, "#334155")
        c.text("main.js", 314, 65, 10, "#e2e8f0", bold=False)
        cols = ["#c084fc", "#38bdf8", "#fbbf24", "#4ade80", "#f472b6"]
        for i in range(10):
            x = 316 + (i % 3) * 8
            c.rect(x, 80 + i * 16, 40 + (i * 53) % 110, 5, cols[i % 5])
        arr = c.render()
        return T.to_image("MP_tex_laptop_layar", arr)
    return _photo_or("MP_tex_laptop_layar", make)


def tex_laptop_keyboard():
    """Dek laptop: tuts hitam di atas aluminium abu, touchpad."""
    def make():
        w, h = 512, 352  # rasio 0.32 x 0.22 m
        c = Canvas(w, h)
        c.rect(0, 0, w, h, "#a8afb7")
        kx, ky, kw, kh, gap = 34, 30, 28, 24, 4
        rows = [15, 14, 13, 12]
        for r, n in enumerate(rows):
            off = r * 8
            for i in range(n):
                c.rect(kx + off + i * (kw + gap), ky + r * (kh + gap), kw, kh, "#1f2329")
        c.rect(kx + 90, ky + 4 * (kh + gap), 260, kh, "#1f2329")      # spasi
        c.rect(kx, ky + 4 * (kh + gap), 80, kh, "#1f2329")
        c.rect(kx + 360, ky + 4 * (kh + gap), 80, kh, "#1f2329")
        c.rect(166, 196, 180, 120, "#9aa1a9")                          # touchpad
        c.stroke_rect(166, 196, 180, 120, 2, "#8a9199")
        arr = c.render()
        return T.to_image("MP_tex_laptop_keyboard", weather(arr, 41, fade=0.0, grime=0.12, scratch=0.05, edge=0.06))
    return _photo_or("MP_tex_laptop_keyboard", make)


def tex_label_botol():
    """Label botol air mineral generik (tanpa merek asli)."""
    def make():
        w, h = 512, 128
        c = Canvas(w, h)
        c.hgradient(0, 0, w, h, "#1d4ed8", "#38bdf8")
        c.rect(0, 84, w, 44, "#ffffff")
        c.rect(0, 80, w, 4, "#93c5fd")
        for k in range(2):
            x0 = k * 256
            c.text("AIR MINERAL", x0 + 128, 44, 30, "#ffffff", "center", baseline="middle",
                   max_width=230)
            c.text("600 ml", x0 + 128, 106, 18, "#1d4ed8", "center", baseline="middle")
        arr = c.render()
        return T.to_image("MP_tex_label_botol", weather(arr, 42, fade=0.02, grime=0.05, scratch=0.04, edge=0.0))
    return _photo_or("MP_tex_label_botol", make)
