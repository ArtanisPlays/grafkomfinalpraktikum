"""Detail kedai yang dimodelkan di Blender mengikuti foto survei (final project/06_food-stalls).

Geometri prosedural (stalls.js, stallClutter.js) tetap menjadi dasar: dinding sekat, isi
konter, galon, lampu TL. Bagian yang tidak cocok dengan foto dibuang oleh kd_pilah.py dan
dibangun ulang di sini:

1. Struktur  : spanduk cetak (foto), konter mozaik berbingkai granit hitam, pintu kayu
               berjendela sempit, noda dinding
2. ExSoe     : etalase penghangat berkaca miring, bangku tunggu baja, bangku plastik merah,
               rak kayu rendah dengan rice cooker, bukaan ke dapur
3. WARAS     : etalase kaca berangka aluminium, wadah plastik, tegakan QRIS, bangku tunggu
               hitam, kursi lipat berbantal oranye, kertas-kertas di dinding, sapu
4. Kedai     : X-banner, poster halal, kemasan snack di baki, tegakan QRIS
5. Unit kosong di barat ExSoe (x -12,86 .. -9,06): kabinet atas kayu lapis dengan lampu TL,
               konter mozaik, papan kayu lapis penutup celah, meja dan kursi di dalam
6. Umum      : poster "BUDAYAKAN BEBERES" di kolom, instalasi listrik tempel

Angka dalam ruang Three (Y atas, Z selatan), diambil dari layoutSpec.js (stalls).
"""

import math
import os

import bmesh
import bpy
from mathutils.bvhtree import BVHTree

import bk_mesh as BM
import bk_util as U
import kd_bentuk as B
from kd_bahan import TEKSTUR, Bahan

PREFIX = "KD"

BEVEL = {"stall_wall": 0.008, "kayu_lapis": 0.004}

TEBAL_SEKAT = 0.12
# pusat pintu belakang per booth, dan x sakelar/stopkontak di dinding belakang
PINTU = {"exsoe": -8.2, "waras": -3.75, "kedai": 0.65}
SAKELAR = {"exsoe": -7.45, "waras": -4.45, "kedai": -0.15}
# (x0, x1, sisi kaki L, panjang kaki, geser U mozaik): sama dengan stalls.js
KONTER = {
    "exsoe": (-8.15, -5.36, -1, 0.8, 0.0),
    "waras": (-5.24, -2.55, 1, 0.75, 0.31),
    "kedai": (-0.75, 1.94, -1, 0.78, 0.71),
}


def apply_bevels(imp):
    n = 0
    for ob in imp.objects:
        if ob.type != "MESH" or not ob.data.materials:
            continue
        base = ob.data.materials[0].name[len(PREFIX) + 5:]
        if base in BEVEL:
            U.add_bevel(ob, width=BEVEL[base])
            n += 1
    U.log(f"bevel pada {n} objek")


class Rakit:
    """Kumpulan MeshBuilder per (label koleksi, nama objek)."""

    def __init__(self, imp):
        self.imp = imp
        self.builders = {}

    def b(self, label, nama, seed=0):
        key = (label, nama)
        if key not in self.builders:
            self.builders[key] = BM.MeshBuilder(f"{PREFIX}_{label}_{nama}", seed=seed)
        return self.builders[key]

    def selesai(self):
        objs = []
        for (label, nama), builder in self.builders.items():
            objs.append(U.detail_object(self.imp, builder, f"{PREFIX}_{label}_{nama}", label))
        return objs


def baca_ubin():
    try:
        with open(os.path.join(TEKSTUR, "mozaik_konter.txt"), encoding="utf-8") as f:
            nx, ny, s = f.read().split()
        return int(nx), int(ny), float(s)
    except OSError:
        return 102, 26, 0.03


# ---------------------------------------------------------------------------
def struktur(R, spec, M):
    st = spec["stalls"]
    depan, muka = st["frontCounterZ"], st["backWallZ"] + 0.14
    ubin = baca_ubin()
    for bo in st["booths"]:
        bid = bo["id"]
        cx, lebar = (bo["minX"] + bo["maxX"]) / 2, bo["maxX"] - bo["minX"]
        b = R.b(f"kedai_{bid}", "struktur")
        B.spanduk(b, cx, lebar, M.spanduk[bid], M, depan)
        x0, x1, sisi, kaki, gu = KONTER[bid]
        B.konter(b, x0, x1, sisi, kaki, M, depan, geser_u=gu, ubin=ubin)
        if bid == "exsoe":
            B.pintu(b, PINTU[bid], M.dapur, M, muka, gagang=False)     # bukaan ke dapur
        else:
            B.pintu(b, PINTU[bid], M.pintu, M, muka)

    # noda dan bekas gosokan di dinding (stiker ber-alpha, 3 mm di depan dinding)
    n = R.b("kedai_umum", "noda")
    half = math.pi / 2
    B.stiker(n, 1.3, 0.7, M.noda, pos=(-6.9, 1.2, muka + 0.003))                       # ExSoe, di atas bangku
    B.stiker(n, 1.2, 0.8, M.noda, pos=(-2.6, 1.0, muka + 0.003), rot=(0, 0, math.pi))   # WARAS, kanan pintu
    B.stiker(n, 1.5, 0.7, M.noda, pos=(-1.6 - 0.063, 1.05, -5.2), rot=(0, -half, 0))    # WARAS, sekat timur
    B.stiker(n, 1.4, 0.8, M.noda, pos=(-1.6 + 0.063, 1.0, -4.5), rot=(0, half, math.pi))
    B.stiker(n, 1.4, 0.7, M.noda, pos=(-5.3 + 0.063, 0.9, -5.2), rot=(0, half, 0))
    B.stiker(n, 1.2, 0.7, M.noda, pos=(-0.75, 0.9, muka + 0.003), rot=(0, 0, math.pi))


def isi_exsoe(R, spec, M):
    st = spec["stalls"]
    top, depan, muka = st["counterHeight"], st["frontCounterZ"], st["backWallZ"] + 0.14
    b = R.b("isi_exsoe", "etalase", seed=11)
    B.etalase_miring(b, B.tempat(-6.8, top, depan - 0.28), M)
    m = R.b("isi_exsoe", "mebel", seed=12)
    B.bangku_tunggu(m, B.tempat(-6.85, 0, muka + 0.36), M.stainless, M.gelap)
    B.bangku_plastik(m, B.tempat(-8.55, 0, -4.55, 0.3), M.merah)
    B.bangku_plastik(m, B.tempat(-7.75, 0, -5.0, -0.2), M.merah)
    B.rak_rendah(m, B.tempat(-5.36 - 0.21, 0, -4.8), M)
    # sertifikat di dinding belakang, di atas bangku
    m.panel(0.21, 0.297, 0.002, M.kertas_qris.name, M.kertas.name, pos=(-6.3, 1.62, muka + 0.004))


def isi_waras(R, spec, M):
    st = spec["stalls"]
    top, depan, muka = st["counterHeight"], st["frontCounterZ"], st["backWallZ"] + 0.14
    half = math.pi / 2
    b = R.b("isi_waras", "etalase", seed=21)
    B.etalase_kotak(b, B.tempat(-4.55, top, depan - 0.28), M)
    B.wadah_plastik(b, B.tempat(-4.0, top, depan - 0.3, 0.08), M, M.sambal)
    B.tegakan_qris(b, B.tempat(-3.8, top, depan - 0.09, -0.1), M)
    m = R.b("isi_waras", "mebel", seed=22)
    xs = -1.6 - 0.06                                    # muka barat sekat timur
    B.bangku_tunggu(m, B.tempat(xs - 0.36, 0, -4.9, -half), M.plastik_hitam, M.gelap)
    B.kursi_lipat(m, B.tempat(xs - 0.27, 0, -3.98, -half + 0.25), M)
    B.sapu(m, B.tempat(-3.12, 0, muka + 0.17), M)
    # kertas di sekat timur (menghadap barat): himbauan, QRIS, daftar menu
    k = R.b("isi_waras", "kertas")
    for mat, w, h, y, z in ((M.kertas_bantuan, 0.297, 0.21, 1.83, -4.36),
                            (M.kertas_qris, 0.21, 0.297, 1.53, -4.49),
                            (M.kertas_menu, 0.21, 0.335, 1.5, -4.24)):
        k.panel(w, h, 0.002, mat.name, M.kertas.name, pos=(xs - 0.003, y, z), rot=(0, -half, 0))


def isi_kedai(R, spec, M):
    st = spec["stalls"]
    top, depan = st["counterHeight"], st["frontCounterZ"]
    half = math.pi / 2
    m = R.b("isi_kedai", "mebel", seed=31)
    B.xbanner(m, B.tempat(-1.15, 0, -5.2, 0.1), M)
    B.tegakan_qris(m, B.tempat(0.2, top, depan - 0.1, 0.1), M)
    m.panel(0.9, 0.24, 0.003, M.poster_halal.name, M.kertas.name,
            pos=(-1.6 + 0.06 + 0.003, 1.6, -3.85), rot=(0, half, 0))
    # kemasan snack di dua baki plastik bening (baki dari stalls.js: 0,45 x 0,14 x 0,34)
    s = R.b("isi_kedai", "snack", seed=32)
    for tx in (-0.1, 0.5):
        for i in range(5):
            for j in range(3):
                mat = M.snack[(i + 2 * j + int(tx * 10)) % len(M.snack)]
                s.box(0.07, 0.045 + s.jitter(0.008), 0.085, mat.name,
                      pos=(tx - 0.16 + i * 0.08, top + 0.04, depan - 0.36 + j * 0.105),
                      rot=(s.jitter(0.25), s.jitter(0.3), 0), bevel=0.004)


KOSONG_X0 = -12.8          # sumbu sekat barat unit kosong (sekat timurnya = sekat barat ExSoe)


def kosong(R, spec, M):
    """Unit kosong di barat ExSoe (foto IMG_20261111_154357). Dinding belakangnya dinding
    utara Wing A; wastafel, papan gabus, APAR, dan rak piring yang sudah ada tetap di tempat."""
    st = spec["stalls"]
    depan = st["frontCounterZ"]
    utara = spec["wings"]["mainHall"]["minZ"] + 0.03                # muka dinding utara
    x0 = KOSONG_X0 + TEBAL_SEKAT / 2
    x1 = st["booths"][0]["minX"] - TEBAL_SEKAT / 2
    cx, lebar = (x0 + x1) / 2, x1 - x0
    half = math.pi / 2
    b = R.b("kedai_kosong", "struktur")
    b.box(TEBAL_SEKAT, 3.1, depan - utara, M.dinding.name, pos=(KOSONG_X0, 1.55, (depan + utara) / 2), bevel=0.008)
    # ambang putih, badan kabinet, dua daun kayu lapis dengan tiang pemisah
    b.box(lebar, 0.09, 0.42, M.putih.name, pos=(cx, 2.045, depan - 0.21), bevel=0.004)
    b.box(lebar, 0.98, 0.38, M.kusen.name, pos=(cx, 2.58, depan - 0.21))
    pw = (lebar - 0.07) / 2
    for s in (-1, 1):
        b.panel(pw - 0.01, 0.97, 0.014, M.kayu_kabinet.name, M.kayu_rak.name,
                pos=(cx + s * (pw / 2 + 0.035), 2.58, depan - 0.012))
        # lampu TL lama di tepi bawah daun kabinet (mati pada siang hari)
        b.box(1.26, 0.03, 0.05, M.putih.name, pos=(cx + s * (pw / 2 + 0.035), 2.125, depan + 0.022), bevel=0.004)
        b.cylinder(0.013, 0.013, 1.2, M.kertas.name, seg=8, pos=(cx + s * (pw / 2 + 0.035), 2.102, depan + 0.03),
                   rot=(0, 0, half))
    b.box(0.07, 0.98, 0.03, M.baja_gelap.name, pos=(cx, 2.58, depan - 0.01))
    B.konter(b, x0, -10.5, 1, 0.7, M, depan, geser_u=0.18, ubin=baca_ubin())
    # papan kayu lapis bersandar menutup celah masuk
    b.panel(1.3, 0.78, 0.012, M.kayu_kabinet.name, M.kayu_rak.name, pos=(-9.78, 0.39, depan + 0.065), rot=(-0.07, 0, 0))

    m = R.b("isi_kosong", "mebel", seed=41)
    mx = x0 + 0.32                                                  # meja gelap di sekat barat
    m.box(0.6, 0.04, 1.25, M.gelap.name, pos=(mx, 0.72, -4.75), bevel=0.004)
    for z in (-5.34, -4.16):
        m.box(0.56, 0.7, 0.03, M.gelap.name, pos=(mx, 0.35, z))
    m.box(0.02, 0.45, 1.15, M.gelap.name, pos=(mx - 0.27, 0.45, -4.75))
    B.kursi_lipat(m, B.tempat(mx + 0.62, 0, -4.6, -half - 0.3), M, bantal=False)
    B.kursi_lipat(m, B.tempat(-10.2, 0, -5.2, 0.5), M, bantal=False)
    n = R.b("kedai_kosong", "noda")
    B.stiker(n, 1.6, 0.9, M.noda, pos=(x0 + 0.003, 0.75, -4.2), rot=(0, half, 0))


def umum(R, spec, M):
    """Poster "BUDAYAKAN BEBERES SETELAH MAKAN" melengkung di kolom timur depan Kedai Minuman
    (foto IMG_20261111_154322). Kolom tengah sudah punya papan yang sama dari paket Wing A."""
    r = spec["columns"]["radiusMain"] + 0.002
    b = R.b("kedai_umum", "poster")
    for col, ry in ((3, -0.6),):
        c = spec["columns"]["mezzanineEdge"][col]
        b.panel(0.36, 0.51, 0.002, M.beberes.name, M.kertas.name, segs=8, bend_r=r,
                pos=(c["x"] + r * math.sin(ry), 1.55, c["z"] + r * math.cos(ry)), rot=(0, ry, 0))


def listrik(R, spec, M):
    """Sakelar, stopkontak ganda, dan pipa PVC tempel ke plafon di dinding belakang."""
    zf = spec["stalls"]["backWallZ"] + 0.14
    pvc, dark = M.pvc.name, M.baja_gelap.name
    for bid, sx in SAKELAR.items():
        b = R.b(f"kedai_{bid}", "listrik")
        b.box(0.085, 0.085, 0.012, pvc, pos=(sx, 1.42, zf + 0.0065), bevel=0.003)
        b.box(0.03, 0.045, 0.006, pvc, pos=(sx, 1.42, zf + 0.0145), bevel=0.002)
        b.box(0.085, 0.145, 0.012, pvc, pos=(sx, 1.25, zf + 0.0065), bevel=0.003)
        for y in (1.215, 1.285):
            b.cylinder(0.02, 0.02, 0.005, dark, seg=16, pos=(sx, y, zf + 0.0145), rot=(math.pi / 2, 0, 0))
        b.cylinder(0.01, 0.01, 3.1 - 1.4625, pvc, seg=8, pos=(sx, (3.1 + 1.4625) / 2, zf + 0.011))
        for y in (1.9, 2.5, 3.0):
            b.box(0.03, 0.02, 0.025, pvc, pos=(sx, y, zf + 0.0125))


def collision_report(imp, details):
    """Hitung tumpang tindih tiap objek detail dengan geometri prosedural yang tersisa."""
    dg = bpy.context.evaluated_depsgraph_get()

    def tree(obs):
        bm = bmesh.new()
        for o in obs:
            me = o.evaluated_get(dg).to_mesh()
            me.transform(o.matrix_world)
            bm.from_mesh(me)
            o.evaluated_get(dg).to_mesh_clear()
        t = BVHTree.FromBMesh(bm)
        bm.free()
        return t

    base = tree([o for o in imp.objects if o.type == "MESH" and o not in details])
    for d in details:
        U.log(f"tabrakan {d.name}: {len(base.overlap(tree([d])))}")


def apply(imp, spec):
    M = Bahan()
    apply_bevels(imp)
    R = Rakit(imp)
    struktur(R, spec, M)
    isi_exsoe(R, spec, M)
    isi_waras(R, spec, M)
    isi_kedai(R, spec, M)
    kosong(R, spec, M)
    umum(R, spec, M)
    listrik(R, spec, M)
    det = R.selesai()
    collision_report(imp, det)
    return det
