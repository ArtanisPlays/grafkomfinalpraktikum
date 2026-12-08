"""Bentuk-bentuk kedai yang dimodelkan di Blender mengikuti foto survei.

Semua fungsi menambah primitif ke MeshBuilder (bk_mesh) dalam ruang Three (Y atas, Z
selatan, satuan meter). Argumen P adalah matriks lokal benda (posisi + putaran Y), M adalah
objek Bahan (kd_bahan). Ukuran diambil dari foto 06_food-stalls dan layoutSpec.js.
"""

import math

from mathutils import Matrix, Vector

import bk_mesh as BM

SUMBU_Y = Vector((0.0, 1.0, 0.0))


def tempat(x, y, z, ry=0.0):
    return BM.t_mat((x, y, z), (0.0, ry, 0.0))


def batang(b, p0, p1, r, mat, seg=8, parent=None):
    """Silinder dari titik p0 ke p1."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    m = Matrix.Translation((p0 + p1) / 2) @ SUMBU_Y.rotation_difference(d.normalized()).to_matrix().to_4x4()
    if parent is not None:
        m = parent @ m
    b.cylinder(r, r, d.length, mat, seg=seg, parent=m)


def bidang(b, pts, mat, parent=None, uv=((0, 0), (1, 0), (1, 1), (0, 1)), hadap=None):
    """Segi empat datar dari empat titik (kiri-bawah, kanan-bawah, kanan-atas, kiri-atas)."""
    p = [Vector(q) for q in pts]
    b.grid_surface([[p[0], p[1]], [p[3], p[2]]], [[uv[0], uv[1]], [uv[3], uv[2]]], mat,
                   parent=parent, smooth=False, expect=Vector(hadap) if hadap else None)


def stiker(b, w, h, mat, pos=(0, 0, 0), rot=(0, 0, 0)):
    """Bidang tipis ber-UV 0..1 menghadap +Z lokal (noda dan stiker ber-alpha di dinding)."""
    bidang(b, [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], mat.name,
           parent=BM.t_mat(pos, rot), hadap=(0, 0, 1))


# ---------------------------------------------------------------------------
# Struktur booth
# ---------------------------------------------------------------------------
def konter(b, x0, x1, sisi_kaki, panjang_kaki, M, depan_z, geser_u=0.0, ubin=(102, 26, 0.03)):
    """Konter depan: bidang mozaik di antara tiang granit hitam, pita dan daun meja granit.

    sisi_kaki: -1 kaki L di ujung kiri (barat), +1 di ujung kanan; kaki menjorok ke belakang.
    Tinggi 0,90 m: mozaik 0..0,78 (26 baris ubin 3 cm), pita 0,78..0,85, daun meja 5 cm.
    """
    g, w = M.granit.name, M.dinding.name
    dalam = 0.56
    zc = depan_z - dalam / 2
    cx, lebar = (x0 + x1) / 2, x1 - x0
    nx, ny, s = ubin
    tm = ny * s                                     # tinggi mozaik
    # badan (sisi penjual dicat putih) dan bidang mozaik sedikit masuk dari muka tiang
    b.box(lebar - 0.02, 0.85, dalam - 0.03, w, pos=(cx, 0.425, zc))
    zm = depan_z - 0.012
    u0, u1 = geser_u, geser_u + (lebar - 0.24) / (nx * s)
    bidang(b, [(x0 + 0.12, 0, zm), (x1 - 0.12, 0, zm), (x1 - 0.12, tm, zm), (x0 + 0.12, tm, zm)],
           M.mozaik.name, uv=((u0, 0), (u1, 0), (u1, 1), (u0, 1)), hadap=(0, 0, 1))
    for x in (x0 + 0.06, x1 - 0.06):                # tiang ujung
        b.box(0.12, 0.85, dalam, g, pos=(x, 0.425, zc), bevel=0.004)
    b.box(lebar - 0.24, 0.85 - tm, 0.024, g, pos=(cx, (0.85 + tm) / 2, depan_z - 0.012))
    # daun meja dari ubin granit 40 cm (sambungan terlihat sebagai garis bevel)
    n = max(1, round((lebar + 0.04) / 0.4))
    pt = (lebar + 0.04) / n
    for i in range(n):
        b.box(pt - 0.003, 0.05, dalam + 0.04, g, pos=(x0 - 0.02 + pt * (i + 0.5), 0.875, zc), bevel=0.005)
    if panjang_kaki > 0:
        kx = x0 + dalam / 2 if sisi_kaki < 0 else x1 - dalam / 2
        kz = depan_z - dalam - panjang_kaki / 2
        b.box(dalam - 0.01, 0.85, panjang_kaki, g, pos=(kx, 0.425, kz), bevel=0.004)
        for i in range(2):
            b.box(dalam + 0.04, 0.05, panjang_kaki / 2 + 0.008, g,
                  pos=(kx, 0.875, depan_z - dalam - panjang_kaki * (0.25 + 0.5 * i) - 0.01), bevel=0.005)


def spanduk(b, cx, lebar_bay, mat, M, depan_z, y0=1.95, y1=3.07, lebar=3.36):
    """Papan lis putih selebar bay dan spanduk cetak (foto) di depannya."""
    h, cy = y1 - y0, (y0 + y1) / 2
    b.box(lebar_bay - 0.12, h, 0.06, M.dinding.name, pos=(cx, cy, depan_z - 0.03))
    b.panel(lebar, h - 0.02, 0.004, mat.name, M.putih.name, pos=(cx, cy, depan_z + 0.009))
    for y in (y0 + 0.004, y1 - 0.004):              # bilah penjepit atas dan bawah
        b.box(lebar + 0.02, 0.014, 0.012, M.gelap.name, pos=(cx, y, depan_z + 0.012))


def pintu(b, dx, daun, M, muka_z, gagang=True):
    """Kusen gelap, daun pintu bertekstur foto (0,85 x 2,08 m), dan gagang tuas stainless.

    muka_z: muka dinding belakang. Daun pintu masuk 2 cm dari muka kusen.
    """
    k = M.kusen.name
    zf = muka_z + 0.02
    for s in (-1, 1):
        b.box(0.05, 2.105, 0.07, k, pos=(dx + s * 0.45, 1.0525, zf), bevel=0.003)
    b.box(0.95, 0.05, 0.07, k, pos=(dx, 2.105, zf), bevel=0.003)
    zl = muka_z + 0.02
    b.panel(0.85, 2.08, 0.03, daun.name, k, pos=(dx, 1.04, zl))
    if gagang:
        ss, z = M.stainless.name, zl + 0.015
        hx = dx - 0.425 + 0.052
        b.box(0.045, 0.23, 0.008, ss, pos=(hx, 0.865, z + 0.004), bevel=0.003)
        b.cylinder(0.009, 0.009, 0.04, ss, seg=10, pos=(hx, 0.915, z + 0.024), rot=(math.pi / 2, 0, 0))
        b.box(0.12, 0.018, 0.018, ss, pos=(hx + 0.05, 0.915, z + 0.045), bevel=0.006)
        b.cylinder(0.011, 0.011, 0.006, M.gelap.name, seg=12, pos=(hx, 0.815, z + 0.009), rot=(math.pi / 2, 0, 0))


# ---------------------------------------------------------------------------
# Mebel
# ---------------------------------------------------------------------------
def bangku_plastik(b, P, mat):
    """Bangku plastik kotak tinggi 46 cm (merah di foto ExSoe)."""
    m = mat.name
    b.box(0.3, 0.03, 0.3, m, pos=(0, 0.445, 0), parent=P, bevel=0.008)
    for sx in (-1, 1):
        for sz in (-1, 1):
            batang(b, (sx * 0.12, 0.43, sz * 0.12), (sx * 0.165, 0, sz * 0.165), 0.018, m, seg=6, parent=P)
    for a in range(4):
        r = BM.t_mat((0, 0, 0), (0, a * math.pi / 2, 0))
        b.box(0.3, 0.03, 0.016, m, pos=(0, 0.2, 0.152), parent=P @ r)


def bangku_tunggu(b, P, dudukan, rangka, kursi=3):
    """Bangku tunggu baja 3 dudukan (ala bandara): balok rangka, dua kaki, dudukan dan
    sandaran pelat, sandaran tangan di kedua ujung. Menghadap +Z lokal."""
    d, r = dudukan.name, rangka.name
    jarak = 0.49
    panjang = jarak * (kursi - 1) + 0.47
    b.box(panjang, 0.05, 0.06, r, pos=(0, 0.36, 0), parent=P)
    for x in (-panjang / 2 + 0.13, panjang / 2 - 0.13):
        b.box(0.05, 0.335, 0.05, r, pos=(x, 0.1675, 0), parent=P)
        b.box(0.06, 0.03, 0.5, r, pos=(x, 0.015, 0.03), parent=P, bevel=0.006)
    for i in range(kursi):
        x = (i - (kursi - 1) / 2) * jarak
        b.box(0.44, 0.025, 0.42, d, pos=(x, 0.42, 0.06), parent=P, bevel=0.012)
        b.box(0.44, 0.4, 0.025, d, pos=(x, 0.65, -0.175), rot=(-0.16, 0, 0), parent=P, bevel=0.012)
    for x in (-panjang / 2 - 0.005, panjang / 2 + 0.005):
        b.box(0.03, 0.03, 0.36, r, pos=(x, 0.63, 0.06), parent=P, bevel=0.008)
        b.box(0.03, 0.22, 0.03, r, pos=(x, 0.52, 0.225), parent=P)
        b.box(0.03, 0.22, 0.03, r, pos=(x, 0.52, -0.1), parent=P)


def kursi_lipat(b, P, M, bantal=True):
    """Kursi lipat rangka pipa dengan dudukan plastik hitam; bantal oranye di WARAS."""
    st, h = M.stainless.name, M.plastik_hitam.name
    for sx in (-0.2, 0.2):
        batang(b, (sx, 0, 0.2), (sx, 0.45, 0.17), 0.011, st, parent=P)
        batang(b, (sx, 0, -0.22), (sx, 0.86, -0.2), 0.011, st, parent=P)
        batang(b, (sx, 0.012, 0.2), (sx, 0.012, -0.22), 0.011, st, parent=P)
    b.box(0.42, 0.03, 0.4, h, pos=(0, 0.455, 0), parent=P, bevel=0.01)
    b.box(0.42, 0.26, 0.025, h, pos=(0, 0.72, -0.205), rot=(-0.08, 0, 0), parent=P, bevel=0.01)
    if bantal:
        b.box(0.38, 0.05, 0.36, M.jok.name, pos=(0, 0.495, 0.005), parent=P, bevel=0.018)


def rak_rendah(b, P, M, panjang=1.0, dalam=0.42, tinggi=0.62):
    """Rak kayu rendah terbuka di belakang konter ExSoe, dengan rice cooker di atasnya."""
    k = M.kayu_rak.name
    b.box(dalam, 0.025, panjang, k, pos=(0, tinggi - 0.0125, 0), parent=P, bevel=0.003)
    b.box(dalam, 0.02, panjang - 0.04, k, pos=(0, tinggi * 0.45, 0), parent=P)
    b.box(dalam, 0.03, panjang - 0.04, k, pos=(0, 0.045, 0), parent=P)
    for z in (-panjang / 2 + 0.01, 0, panjang / 2 - 0.01):
        b.box(dalam, tinggi - 0.025, 0.02, k, pos=(0, (tinggi - 0.025) / 2, z), parent=P)
    b.box(0.012, tinggi - 0.025, panjang, k, pos=(dalam / 2 - 0.006, (tinggi - 0.025) / 2, 0), parent=P)
    # rice cooker merah tua dengan tutup hitam
    z = -panjang * 0.22
    b.cylinder(0.15, 0.16, 0.2, M.rice_cooker.name, seg=18, pos=(0, tinggi + 0.1, z), parent=P)
    b.cylinder(0.13, 0.152, 0.05, M.gelap.name, seg=18, pos=(0, tinggi + 0.225, z), parent=P)
    b.box(0.07, 0.015, 0.03, M.gelap.name, pos=(0, tinggi + 0.258, z), parent=P, bevel=0.005)
    # mangkuk dan kotak di rak tengah
    b.cylinder(0.075, 0.045, 0.05, M.mangkuk.name, seg=12, pos=(-0.02, tinggi + 0.025, panjang * 0.22), parent=P)
    b.box(0.24, 0.14, 0.3, M.ijuk.name, pos=(-0.03, tinggi * 0.45 + 0.08, panjang * 0.2), parent=P, bevel=0.006)


# ---------------------------------------------------------------------------
# Etalase
# ---------------------------------------------------------------------------
def etalase_miring(b, P, M, w=0.92, d=0.46, h=0.68):
    """Etalase penghangat ExSoe: rangka aluminium, kaca depan miring, dua rak, lampu
    penghangat, potongan ayam goreng. Sisi depan (pembeli) = +Z lokal."""
    a, kaca = M.alu.name, M.kaca_etalase.name
    atas_d = 0.27
    zb, zt = d / 2 - 0.015, -d / 2 + atas_d - 0.015       # z tiang depan di bawah dan di atas
    b.box(w, 0.05, d, a, pos=(0, 0.025, 0), parent=P, bevel=0.004)
    b.box(w, 0.035, atas_d, a, pos=(0, h - 0.0175, -d / 2 + atas_d / 2), parent=P, bevel=0.004)
    for x in (-w / 2 + 0.015, w / 2 - 0.015):
        b.box(0.03, h - 0.08, 0.03, a, pos=(x, h / 2, -d / 2 + 0.015), parent=P)
        batang(b, (x, 0.05, zb), (x, h - 0.035, zt), 0.014, a, seg=4, parent=P)
    xi = w / 2 - 0.03
    y0, y1 = 0.05, h - 0.035
    bidang(b, [(-xi, y0, zb), (xi, y0, zb), (xi, y1, zt), (-xi, y1, zt)], kaca, parent=P)          # depan
    bidang(b, [(-xi, y0, -d / 2 + 0.015), (xi, y0, -d / 2 + 0.015), (xi, y1, -d / 2 + 0.015),
               (-xi, y1, -d / 2 + 0.015)], kaca, parent=P)                                        # belakang
    for x in (-w / 2 + 0.015, w / 2 - 0.015):                                                     # samping
        bidang(b, [(x, y0, -d / 2 + 0.015), (x, y0, zb), (x, y1, zt), (x, y1, -d / 2 + 0.015)], kaca, parent=P)
    # rak kawat (pelat tipis) mengikuti kemiringan kaca
    rak = ((0.25, 0.34), (0.45, 0.26))
    for y, dd in rak:
        b.box(w - 0.07, 0.008, dd, M.stainless.name, pos=(0, y, -d / 2 + 0.02 + dd / 2), parent=P)
    for x in (-0.2, 0.2):                                 # lampu penghangat
        b.sphere(0.032, M.lampu.name, seg=10, rings=6, pos=(x, h - 0.075, -d / 2 + 0.13), parent=P)
        b.cylinder(0.014, 0.014, 0.03, a, seg=8, pos=(x, h - 0.045, -d / 2 + 0.13), parent=P)
    # ayam goreng: di dasar, rak bawah, rak atas
    for y, dd, n in ((0.05, 0.36, 7), (0.254, 0.3, 6), (0.454, 0.22, 4)):
        for i in range(n):
            px = -w / 2 + 0.12 + (w - 0.24) * (i + 0.5) / n + b.jitter(0.02)
            pz = -d / 2 + 0.04 + dd / 2 + b.jitter(dd * 0.28)
            r = 0.045 + b.jitter(0.008)
            mat = M.ayam.name if b.rng.random() < 0.6 else M.ayam_tua.name
            b.sphere(r, mat, seg=7, rings=5, pos=(px, y + r * 0.62, pz), rot=(b.jitter(1.5), b.jitter(1.5), 0),
                     scale=(1.25, 0.68, 0.95), parent=P)
    # kartu "Payment QRIS only" menempel di kaca depan
    miring = -math.atan2(zb - zt, y1 - y0)
    b.panel(0.11, 0.15, 0.002, M.kertas.name, M.kertas.name,
            pos=(0.12, 0.3, zb - (0.3 - y0) * (zb - zt) / (y1 - y0) + 0.004), rot=(miring, 0, 0), parent=P)


def etalase_kotak(b, P, M, w=0.7, d=0.42, h=0.78):
    """Etalase kaca berangka aluminium WARAS: tiga tingkat piring lauk."""
    a, kaca = M.alu.name, M.kaca_etalase.name
    t = 0.022
    for x in (-w / 2 + t / 2, w / 2 - t / 2):
        for z in (-d / 2 + t / 2, d / 2 - t / 2):
            b.box(t, h, t, a, pos=(x, h / 2, z), parent=P)
    for y in (t / 2, h - t / 2):
        for z in (-d / 2 + t / 2, d / 2 - t / 2):
            b.box(w - 2 * t, t, t, a, pos=(0, y, z), parent=P)
        for x in (-w / 2 + t / 2, w / 2 - t / 2):
            b.box(t, t, d - 2 * t, a, pos=(x, y, 0), parent=P)
    xi, zi = w / 2 - t / 2, d / 2 - t / 2
    for z in (-zi, zi):
        bidang(b, [(-xi, t, z), (xi, t, z), (xi, h - t, z), (-xi, h - t, z)], kaca, parent=P)
    for x in (-xi, xi):
        bidang(b, [(x, t, -zi), (x, t, zi), (x, h - t, zi), (x, h - t, -zi)], kaca, parent=P)
    bidang(b, [(-xi, h - 0.004, -zi), (xi, h - 0.004, -zi), (xi, h - 0.004, zi), (-xi, h - 0.004, zi)], kaca, parent=P)
    b.box(w - 2 * t, 0.012, d - 2 * t, M.stainless.name, pos=(0, t + 0.006, 0), parent=P)
    lauk = (M.sambal, M.sayur, M.tempe, M.telur, M.ayam, M.ayam_tua)
    k = 0
    for y in (0.28, 0.52):
        b.box(w - 2 * t, 0.006, d - 2 * t, kaca, pos=(0, y, 0), parent=P)
        for z in (-d / 2 + t / 2, d / 2 - t / 2):
            b.box(w - 2 * t, 0.012, 0.012, a, pos=(0, y, z), parent=P)
    for y in (t + 0.012, 0.283, 0.523):
        for i in range(3):
            x = (i - 1) * 0.2 + b.jitter(0.012)
            z = b.jitter(0.05)
            b.cylinder(0.085, 0.055, 0.045, M.stainless.name if k % 2 else M.mangkuk.name, seg=14,
                       pos=(x, y + 0.0225, z), parent=P)
            b.cylinder(0.076, 0.076, 0.014, lauk[k % len(lauk)].name, seg=12, pos=(x, y + 0.046, z), parent=P)
            k += 1
    # kertas "Pembayaran wajib menggunakan QRIS" ditempel di kaca depan
    b.panel(0.25, 0.177, 0.002, M.kertas_bantuan.name, M.kertas.name, pos=(0.05, 0.4, d / 2 + 0.003), parent=P)


def wadah_plastik(b, P, M, isi):
    """Wadah plastik bening bertutup di atas konter."""
    b.box(0.3, 0.11, 0.22, M.wadah.name, pos=(0, 0.055, 0), parent=P, bevel=0.012)
    b.box(0.26, 0.05, 0.18, isi.name, pos=(0, 0.035, 0), parent=P, bevel=0.01)
    b.box(0.315, 0.014, 0.235, M.wadah.name, pos=(0, 0.117, 0), parent=P, bevel=0.005)


def tegakan_qris(b, P, M):
    """Tegakan akrilik kecil berisi kertas QRIS."""
    b.box(0.13, 0.012, 0.07, M.wadah.name, pos=(0, 0.006, 0), parent=P)
    b.panel(0.115, 0.165, 0.004, M.kertas_qris.name, M.kertas.name, pos=(0, 0.09, 0), rot=(-0.2, 0, 0), parent=P)


def xbanner(b, P, M, w=0.6, h=1.6):
    """X-banner Kedai Minuman 60 x 160 cm dengan tiang silang di belakangnya."""
    g = M.gelap.name
    b.panel(w, h, 0.003, M.xbanner.name, M.putih.name, pos=(0, 0.15 + h / 2, 0), rot=(-0.06, 0, 0), parent=P)
    y0, y1 = 0.15, 0.15 + h
    for s in (-1, 1):
        batang(b, (s * w / 2, y0, -0.02), (-s * w / 2, y1, -0.11), 0.006, g, seg=6, parent=P)
        batang(b, (s * w / 2, y0, -0.02), (s * 0.2, 0.0, -0.3), 0.006, g, seg=6, parent=P)
    batang(b, (0, 0.95, -0.07), (0, 0.0, -0.42), 0.007, g, seg=6, parent=P)


def sapu(b, P, M):
    """Sapu bergagang biru bersandar di dinding."""
    batang(b, (0, 0.14, 0.0), (0.02, 1.3, -0.16), 0.011, M.sapu.name, seg=8, parent=P)
    b.box(0.3, 0.16, 0.05, M.ijuk.name, pos=(0, 0.08, 0.01), rot=(-0.12, 0, 0), parent=P, bevel=0.01)
