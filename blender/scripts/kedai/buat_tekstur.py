"""Buat tekstur foto paket kedai dari foto referensi (Python biasa, bukan Blender).

    python blender/scripts/kedai/buat_tekstur.py [--cek FOLDER]

Sumber : final project/06_food-stalls/*.jpg (foto survei 11 November 2026, tidak ikut repo)
Keluaran: blender/tekstur/kedai/*.jpg|png (ikut repo, dipakai kd_foto.py saat build)

Setiap tekstur adalah potongan foto yang diluruskan (transformasi perspektif) dari empat
titik sudut yang dipilih di foto asli (koordinat piksel foto 4096 x 3072, urutan kiri-atas,
kanan-atas, kanan-bawah, kiri-bawah). Butuh Pillow dan numpy.
"""

import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
SRC = os.path.join(REPO, "final project", "06_food-stalls")
OUT = os.path.join(REPO, "blender", "tekstur", "kedai")
CEK = sys.argv[sys.argv.index("--cek") + 1] if "--cek" in sys.argv else None

P923 = "IMG20261111153923.jpg"     # ExSoe dan WARAS dari depan
P322 = "IMG_20261111_154322.jpg"   # Kedai Minuman
P342 = "IMG_20261111_154342.jpg"   # ExSoe dari dekat (mozaik konter)
P351 = "IMG_20261111_154351.jpg"   # WARAS dari dekat (poster kolom, kertas dinding)
P357 = "IMG_20261111_154357.jpg"   # unit kosong (daun pintu, kabinet kayu lapis)

_cache = {}


def foto(name):
    if name not in _cache:
        _cache[name] = ImageOps.exif_transpose(Image.open(os.path.join(SRC, name))).convert("RGB")
    return _cache[name]


def luruskan(img, quad, size):
    """Petakan segi empat quad (TL, TR, BR, BL) di img ke persegi panjang size."""
    w, h = size
    dst = [(0, 0), (w, 0), (w, h), (0, h)]
    a, b = [], []
    for (x, y), (u, v) in zip(dst, quad):
        a.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        a.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        b += [u, v]
    coef = np.linalg.solve(np.array(a, dtype=np.float64), np.array(b, dtype=np.float64))
    return img.transform(size, Image.PERSPECTIVE, tuple(coef), Image.BICUBIC)


def simpan(img, name, quality=88):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    if name.endswith(".png"):
        img.save(path, optimize=True)
    else:
        img.convert("RGB").save(path, quality=quality, optimize=True, progressive=False)
    print(f"  {name:28s} {img.size[0]:5d} x {img.size[1]:<5d} {os.path.getsize(path) / 1024:6.0f} KB")
    if CEK:
        os.makedirs(CEK, exist_ok=True)
        img.convert("RGB").save(os.path.join(CEK, os.path.splitext(name)[0] + ".jpg"), quality=85)
    return img


def tambal_datar(img, box, arah="x"):
    """Tutup benda yang menghalangi (lampu, pita) dengan gradasi dari tepi kiri-kanan
    (arah x) atau atas-bawah (arah y) kotaknya."""
    a = np.asarray(img).astype(np.float32).copy()
    x0, y0, x1, y1 = box
    if arah == "x":
        left = a[y0:y1, max(x0 - 6, 0):x0].mean(axis=1, keepdims=True)
        right = a[y0:y1, x1:x1 + 6].mean(axis=1, keepdims=True)
        t = np.linspace(0, 1, x1 - x0)[None, :, None]
        a[y0:y1, x0:x1] = left * (1 - t) + right * t
    else:
        top = a[max(y0 - 6, 0):y0, x0:x1].mean(axis=0, keepdims=True)
        bot = a[y1:y1 + 6, x0:x1].mean(axis=0, keepdims=True)
        t = np.linspace(0, 1, y1 - y0)[:, None, None]
        a[y0:y1, x0:x1] = top * (1 - t) + bot * t
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def salin_geser(img, box, dx, dy, bulu=10):
    """Timpa kotak dengan isi kotak yang sama digeser (dx, dy), tepi dibaurkan."""
    x0, y0, x1, y1 = box
    src = img.crop((x0 + dx, y0 + dy, x1 + dx, y1 + dy))
    mask = Image.new("L", (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(mask).rectangle((bulu, bulu, x1 - x0 - bulu, y1 - y0 - bulu), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(bulu / 2))
    out = img.copy()
    out.paste(src, (x0, y0), mask)
    return out


def ratakan_cahaya(img, radius, kuat=0.6):
    """Kurangi gradasi cahaya besar (silau lampu, bayangan) tanpa mengubah warna lokal."""
    a = np.asarray(img).astype(np.float32)
    lum = a.mean(axis=2)
    low = np.asarray(Image.fromarray(lum.astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))).astype(np.float32)
    gain = (low.mean() / np.maximum(low, 1.0)) ** kuat
    return Image.fromarray(np.clip(a * gain[..., None], 0, 255).astype(np.uint8))


def kontras(img, hitam=0.02, putih=0.98, gamma=1.0):
    a = np.asarray(img).astype(np.float32) / 255
    lo, hi = np.quantile(a, hitam), np.quantile(a, putih)
    a = np.clip((a - lo) / max(hi - lo, 1e-3), 0, 1) ** gamma
    return Image.fromarray((a * 255).astype(np.uint8))


# ---------------------------------------------------------------------------
# Spanduk booth: dicetak 3,36 x 1,12 m di model (3 : 1)
# ---------------------------------------------------------------------------
SPANDUK = (1536, 512)


def spanduk():
    im = luruskan(foto(P923), [(1600, 1352), (2803, 1432), (2806, 1886), (1576, 1835)], SPANDUK)
    im = tambal_datar(im, (470, 0, 560, 36), "x")          # lampu di depan tepi atas
    simpan(kontras(im, 0.01, 0.995), "spanduk_exsoe.jpg")

    im = luruskan(foto(P923), [(3048, 1446), (3996, 1512), (4018, 1934), (3058, 1891)], SPANDUK)
    simpan(kontras(im, 0.01, 0.995), "spanduk_waras.jpg")

    im = luruskan(foto(P322), [(980, 332), (2853, 64), (2829, 873), (972, 978)], SPANDUK)
    im = ratakan_cahaya(im, 90, 0.55)                       # silau lampu di belakang spanduk
    simpan(kontras(im, 0.01, 0.995), "spanduk_kedai.jpg")


# ---------------------------------------------------------------------------
# X-banner Kedai Minuman (60 x 160 cm), poster kolom, kertas dinding
# ---------------------------------------------------------------------------
def xbanner():
    im = luruskan(foto(P322), [(1602, 1392), (1934, 1399), (1894, 2275), (1549, 2275)], (480, 1280))
    # Bagian bawah tertutup konter dan galon: isi dengan warna tepi kiri spanduk, sisakan
    # gambar gelas yang masih terlihat (x < 150, y < 1030)
    a = np.asarray(im).astype(np.float32).copy()
    hijau = np.array([186.0, 202.0, 80.0], dtype=np.float32)   # hijau muda latar spanduk
    for y in range(835, 1280):
        col = hijau * (1 - 0.22 * (y - 835) / 445)
        if y < 1030:
            t = np.clip((np.arange(480) - 140) / 22, 0, 1)[:, None]
            a[y] = a[y] * (1 - t) + col * t
        else:
            a[y] = col
    simpan(kontras(Image.fromarray(a.astype(np.uint8)), 0.01, 0.995), "xbanner_kedai.jpg")


def poster():
    im = luruskan(foto(P351), [(334, 729), (986, 774), (1022, 1665), (395, 1699)], (724, 1024))
    simpan(kontras(im, 0.01, 0.99), "poster_beberes.jpg")

    im = luruskan(foto(P351), [(3149, 979), (3387, 939), (3384, 1165), (3144, 1183)], (512, 362))
    simpan(kontras(im, 0.02, 0.97), "kertas_mohon_bantuan.jpg")
    im = luruskan(foto(P351), [(3113, 1209), (3262, 1201), (3276, 1495), (3112, 1492)], (362, 512))
    simpan(kontras(im, 0.02, 0.97), "kertas_qris.jpg")
    im = luruskan(foto(P351), [(3286, 1195), (3468, 1183), (3466, 1529), (3293, 1508)], (362, 580))
    simpan(kontras(im, 0.02, 0.97), "kertas_menu_waras.jpg")

    im = luruskan(foto(P322), [(995, 1222), (1415, 1313), (1402, 1462), (990, 1413)], (900, 240))
    simpan(kontras(im, 0.02, 0.98), "poster_halal_tiga.jpg")


# ---------------------------------------------------------------------------
# Pintu (daun pintu unit kosong, 0,85 x 2,08 m) dan kayu lapis kabinet atas
# ---------------------------------------------------------------------------
def pintu():
    im = luruskan(foto(P357), [(2734, 1177), (3192, 1178), (3156, 2342), (2688, 2288)], (420, 1028))
    im = ratakan_cahaya(im, 120, 0.35)
    # stiker KELUAR dan stiker wifi dihapus (ditimpa serat kayu di bawahnya)
    simpan(salin_geser(im, (176, 96, 370, 272), 0, 285, bulu=14), "pintu_kayu.jpg")


def dapur():
    """Pemandangan dapur lewat bukaan pintu belakang ExSoe (dipasang sebagai gambar datar)."""
    im = luruskan(foto(P342), [(1172, 1030), (1456, 1030), (1456, 2058), (1172, 2058)], (420, 1028))
    simpan(im, "pintu_dapur.jpg")


def kayu_lapis():
    im = foto(P357).crop((1000, 20, 2100, 470)).resize((1024, 420), Image.LANCZOS)
    simpan(ratakan_cahaya(im, 140, 0.5), "kayu_lapis_kabinet.jpg")


# ---------------------------------------------------------------------------
# Mozaik konter: potongan foto diluruskan, lalu dipaskan ke grid ubin supaya tepi
# tekstur jatuh di garis nat (bisa diulang tanpa sambungan yang terlihat)
# ---------------------------------------------------------------------------
PX = 24            # piksel per ubin di tekstur akhir
UBIN = 0.03        # ukuran nyata satu ubin + nat (m); 26 baris = 0,78 m (tinggi bidang mozaik)


def _jarak_grid(profil, lo, hi):
    p = profil - profil.mean()
    ac = np.correlate(p, p, "full")[len(p) - 1:]
    k = lo + int(np.argmax(ac[lo:hi]))
    y0, y1, y2 = ac[k - 1], ac[k], ac[k + 1]
    return k + 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2)


def _fase(profil, step):
    best, arg = -1e9, 0
    for o in range(step):
        s = profil[o::step].mean()
        if s > best:
            best, arg = s, o
    return arg


def mozaik():
    raw = luruskan(foto(P342), [(2114, 2139), (3042, 2103), (3042, 2608), (2106, 2750)], (1952, 928))
    lum = np.asarray(raw.convert("L")).astype(np.float32)
    hp = lum - np.asarray(raw.convert("L").filter(ImageFilter.GaussianBlur(24))).astype(np.float32)
    px = _jarak_grid(hp[200:700].mean(axis=0), 22, 44)
    py = _jarak_grid(hp[:, 300:1600].mean(axis=1), 22, 44)
    w = int(round(raw.size[0] * PX / px))
    h = int(round(raw.size[1] * PX / py))
    im = raw.resize((w, h), Image.LANCZOS)
    im = ratakan_cahaya(im, 4 * PX, 0.7)
    lum = np.asarray(im.convert("L")).astype(np.float32)
    hp = lum - np.asarray(im.convert("L").filter(ImageFilter.GaussianBlur(PX))).astype(np.float32)
    ox = _fase(hp.mean(axis=0), PX)
    oy = _fase(hp.mean(axis=1), PX)
    nx = (w - ox - 2) // PX
    ny = (h - oy - 2) // PX
    ny = min(ny, 26)
    y0 = oy + ((h - oy) // PX - ny) * PX        # ambil baris paling bawah (dekat lantai)
    im = im.crop((ox, y0, ox + nx * PX, y0 + ny * PX))
    print(f"  mozaik: jarak grid {px:.2f} x {py:.2f} px, fase ({ox}, {oy}), {nx} x {ny} ubin")
    # samakan terang rata-rata tiap kolom supaya tepi kiri dan kanan tekstur menyambung
    a = np.asarray(im).astype(np.float32)
    kol = a.mean(axis=(0, 2))
    lebar = 5 * PX
    halus = np.convolve(np.concatenate([kol[-lebar:], kol, kol[:lebar]]), np.ones(lebar) / lebar, "same")[lebar:-lebar]
    im = Image.fromarray(np.clip(a * (kol.mean() / halus)[None, :, None], 0, 255).astype(np.uint8))
    # noda saus merah yang mencolok ditimpa ubin dua kolom di sebelahnya (kelipatan grid)
    im = salin_geser(im, (31 * PX + 12, 20 * PX, 33 * PX + 12, ny * PX), 2 * PX, 0, bulu=4)
    a = np.asarray(kontras(im, 0.005, 0.995)).astype(np.float32)
    a *= np.array([1.05, 1.0, 0.92], dtype=np.float32)      # foto agak kebiruan; ubin aslinya krem-coklat
    # Potongan + cerminannya berdampingan: tepi kiri dan kanan tekstur menjadi baris ubin yang
    # sama, sehingga pengulangan tidak meninggalkan garis sambungan (periode 3,06 m, lebih
    # lebar dari konter mana pun)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    dua = Image.new("RGB", (im.size[0] * 2, im.size[1]))
    dua.paste(im, (0, 0))
    dua.paste(ImageOps.mirror(im), (im.size[0], 0))
    dua = dua.resize((2048, round(2048 * dua.size[1] / dua.size[0])), Image.LANCZOS)
    simpan(dua, "mozaik_konter.jpg", quality=86)
    with open(os.path.join(OUT, "mozaik_konter.txt"), "w", encoding="utf-8") as f:
        f.write(f"{2 * nx} {ny} {UBIN}\n")                   # kolom, baris, meter per ubin (dibaca kd_detail.py)
    return 2 * nx, ny


# ---------------------------------------------------------------------------
# Noda dinding (prosedural, alpha): rembesan dan bekas gosokan di dinding sekat
# ---------------------------------------------------------------------------
def noda():
    rng = np.random.default_rng(7)
    n = 256

    def noise(scale):
        small = rng.random((n // scale + 2, n // scale + 2)).astype(np.float32)
        return np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC)).astype(np.float32) / 255

    f = 0.5 * noise(64) + 0.3 * noise(24) + 0.2 * noise(8)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / (n - 1)
    edge = np.clip(np.minimum.reduce([xx, 1 - xx, yy, 1 - yy]) * 5, 0, 1)   # pudar di tepi
    a = np.clip((f - 0.44) * 3.0, 0, 1) ** 1.5 * edge * 0.34
    rgb = np.stack([np.full((n, n), 122), np.full((n, n), 100), np.full((n, n), 76)], axis=2).astype(np.uint8)
    img = Image.fromarray(np.dstack([rgb, (a * 255).astype(np.uint8)]), "RGBA")
    simpan(img, "noda_dinding.png")


def main():
    print("tekstur ->", OUT)
    spanduk()
    poster()
    pintu()
    dapur()
    kayu_lapis()
    mozaik()
    noda()
    xbanner()


if __name__ == "__main__":
    main()
