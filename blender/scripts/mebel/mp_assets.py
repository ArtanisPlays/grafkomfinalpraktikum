"""Builder geometri aset paket 4.

Setiap fungsi membangun SATU mesh unik di ruang lokal Three.js (angka
disalin dari furniture.js / props.js), lalu MeshBuilder mengonversinya ke
ruang Blender. Penempatan dan linked duplicate diatur di build_mebel.py.

Tahap 2 (blockout): bentuk mengikuti kode prosedural apa adanya.
"""

import math

from mathutils import Vector

from mp_util import MeshBuilder, t_mat

# ---------------------------------------------------------------------------
# Material per peran (mudah diganti di tahap detail)
# ---------------------------------------------------------------------------
TOP_WHITE = "MP_mat_laminasi_putih"
FRAME_WHITE = "MP_mat_baja_putih"
WOOD = "MP_mat_kayu_gelap"


# ---------------------------------------------------------------------------
# 1. Meja kantin + 2 bangku (furniture.js createCanteenBenchTable)
# ---------------------------------------------------------------------------
RUBBER = "MP_mat_karet_hitam"


def build_canteen_table(spec, mats):
    """Ukuran utama sama dengan furniture.js. Tambahan detail tahap 3:
    bevel tepi, sumbat kaki karet, dua rel bawah dudukan bangku, dan
    sedikit ketidakrataan posisi papan bangku."""
    L, W, H = spec["length"], spec["width"], spec["height"]
    b = MeshBuilder("MP_mesh_meja_kantin", seed=11)
    top_t, apron_h = 0.04, 0.045
    tube, cap_h = 0.04, 0.012

    b.box(L, top_t, W, TOP_WHITE, pos=(0, H - top_t / 2, 0), bevel=0.006)
    for zs in (-1, 1):
        b.box(L - 0.08, apron_h, 0.03, FRAME_WHITE,
              pos=(0, H - top_t - apron_h / 2, zs * (W / 2 - 0.05)), bevel=0.003, seg=1)

    leg_h = H - top_t - cap_h
    span_z = W - 0.1
    xs = (-L / 2 + 0.14, 0.0, L / 2 - 0.14)
    for lx in xs:
        for zs in (-1, 1):
            lz = zs * (span_z / 2 - 0.02)
            b.box(tube, leg_h, tube, FRAME_WHITE, pos=(lx, cap_h + leg_h / 2, lz), bevel=0.004, seg=1)
            b.box(tube + 0.006, cap_h, tube + 0.006, RUBBER, pos=(lx, cap_h / 2, lz), bevel=0.003, seg=1)
        b.box(0.04, 0.035, span_z - tube, FRAME_WHITE, pos=(lx, 0.12, 0), bevel=0.003, seg=1)
    b.box(L - 0.28, 0.035, 0.035, FRAME_WHITE, pos=(0, 0.12, 0), bevel=0.003, seg=1)

    bench_len, bench_w, bench_h, seat_t = L - 0.14, 0.28, 0.44, 0.035
    btube = 0.035
    off = W / 2 + 0.24
    for zs in (-1, 1):
        bz = zs * off
        b.box(bench_len + b.jitter(0.004), seat_t, bench_w, WOOD,
              pos=(b.jitter(0.004), bench_h - seat_t / 2, bz + b.jitter(0.004)),
              rot=(b.jitter(0.004), b.jitter(0.003), 0), bevel=0.008)
        for inner in (-1, 1):  # rel memanjang di bawah dudukan
            b.box(bench_len - 0.12, 0.025, 0.025, FRAME_WHITE,
                  pos=(0, bench_h - seat_t - 0.0125, bz + inner * (bench_w / 2 - 0.04)), bevel=0.003, seg=1)
        bl_h = bench_h - seat_t - cap_h - 0.025
        for lx in xs:
            for inner in (-1, 1):
                bzz = bz + inner * (bench_w / 2 - 0.04)
                b.box(btube, bl_h, btube, FRAME_WHITE,
                      pos=(lx, cap_h + bl_h / 2, bzz), bevel=0.0035, seg=1)
                b.box(btube + 0.006, cap_h, btube + 0.006, RUBBER, pos=(lx, cap_h / 2, bzz), bevel=0.003, seg=1)
            b.box(0.035, 0.03, bench_w - 0.06 - btube, FRAME_WHITE, pos=(lx, 0.12, bz), bevel=0.003, seg=1)
    return b.to_mesh(mats)


# ---------------------------------------------------------------------------
# 2. Meja lesehan (furniture.js createLesehanTable), varian A / B
# ---------------------------------------------------------------------------
LESEHAN = dict(height=0.34, top_t=0.035, apron_h=0.055, leg=0.072, inset=0.045)


def lesehan_tilt(d):
    """Sudut miring dan angkat Z persis seperti furniture.js."""
    h, inset = LESEHAN["height"], LESEHAN["inset"]
    lean = math.pi / 2 - math.atan2(inset, h)
    c, s = math.cos(lean), math.sin(lean)
    edge_y = h * c - (d / 2) * s
    leg_tip_y = -(d / 2 - inset) * s
    return lean, -min(edge_y, leg_tip_y)


def tilt_lift_from_mesh(mesh, lean):
    """Angkat Z agar titik terendah mesh yang dimiringkan tepat di lantai."""
    from mathutils import Matrix
    r = Matrix.Rotation(lean, 3, "X")
    return -min((r @ v.co).z for v in mesh.vertices)


def build_lesehan_table(w, d, mats, variant="A"):
    p = LESEHAN
    h, top_t, apron_h, leg, inset = p["height"], p["top_t"], p["apron_h"], p["leg"], p["inset"]
    # Varian A/B: seed berbeda (posisi tekstur, ketidakrataan papan, putaran kaki)
    # dan celah papan sedikit berbeda.
    b = MeshBuilder(f"MP_mesh_meja_lesehan_{variant}", seed=101 if variant == "A" else 202)
    gap = 0.007 if variant == "A" else 0.0085
    n = 4
    plank_d = (d - gap * (n - 1)) / n
    for i in range(n):
        pz = -d / 2 + plank_d / 2 + i * (plank_d + gap) + b.jitter(0.0015)
        t = top_t + b.jitter(0.0008)
        b.box(w + b.jitter(0.004), t, plank_d + b.jitter(0.001), WOOD,
              pos=(b.jitter(0.003), h - t / 2 + b.jitter(0.0006), pz),
              rot=(b.jitter(0.004), b.jitter(0.002), b.jitter(0.0015)), bevel=0.004)

    apron_y = h - top_t - apron_h / 2
    for zs in (-1, 1):
        b.box(w - inset * 2, apron_h, 0.028, WOOD,
              pos=(0, apron_y, zs * (d / 2 - inset - 0.014)), bevel=0.003)
    for xs in (-1, 1):
        b.box(0.028, apron_h, d - inset * 2 - 0.056, WOOD,
              pos=(xs * (w / 2 - inset - 0.014), apron_y, 0), bevel=0.003)

    for bx in (-w * 0.18, w * 0.18):
        b.box(0.04, 0.035, d - inset * 2 - 0.04, WOOD,
              pos=(bx + b.jitter(0.01), h - top_t - 0.018, 0), bevel=0.003)

    leg_h = h - top_t
    lx = w / 2 - inset - leg / 2
    lz = d / 2 - inset - leg / 2
    for xs in (-1, 1):
        for zs in (-1, 1):
            b.box(leg, leg_h, leg, WOOD, pos=(xs * lx, leg_h / 2, zs * lz),
                  rot=(0, b.jitter(0.03), 0), bevel=0.006)
    return b.to_mesh(mats)


# ---------------------------------------------------------------------------
# 3. Printing station (props.js buildPrintingStation)
#    Ukuran blok utama sama dengan kode. Detail tahap 3: bevel, roda kastor
#    dengan garpu dan pelat, pelat bertulisan terpisah (UV 0..1), bezel layar,
#    dan bibir baki kertas di bawah slot keluaran.
# ---------------------------------------------------------------------------
def build_printing_station(mats):
    b = MeshBuilder("MP_mesh_printing_station", seed=303)
    BLK, STEEL, WHITE = "MP_mat_hitam", "MP_mat_baja", "MP_mat_kabinet_putih"
    for wx, wz in ((-0.36, -0.22), (0.36, -0.22), (-0.36, 0.22), (0.36, 0.22)):
        b.cylinder(0.03, 0.03, 0.022, BLK, seg=16, pos=(wx, 0.03, wz), rot=(0, 0, math.pi / 2))
        b.cylinder(0.008, 0.008, 0.026, STEEL, seg=8, pos=(wx, 0.03, wz), rot=(0, 0, math.pi / 2))
        for fx in (-0.015, 0.015):
            b.box(0.003, 0.034, 0.03, STEEL, pos=(wx + fx, 0.047, wz))
        b.box(0.05, 0.005, 0.05, STEEL, pos=(wx, 0.0625, wz), bevel=0.002, seg=1)
    b.box(0.86, 0.86, 0.56, WHITE, pos=(0, 0.49, 0), bevel=0.008)
    for sx in (-0.435, 0.435):
        b.box(0.03, 1.12, 0.54, "MP_mat_teal", pos=(sx, 0.62, 0), bevel=0.006)
    # panel bawah (SIDU) + bibir baki kertas
    b.panel(0.82, 0.58, 0.02, "MP_mat_ps_bawah", WHITE, pos=(0, 0.36, 0.285))
    b.box(0.5, 0.012, 0.06, BLK, pos=(0, 0.14, 0.325), bevel=0.003, seg=1)
    b.box(0.52, 0.03, 0.012, BLK, pos=(0, 0.13, 0.349), bevel=0.003, seg=1)
    # konsol miring + panel petunjuk di muka depannya
    cm = t_mat((0, 1.04, 0.04), (-0.35, 0, 0))
    b.box(0.84, 0.34, 0.44, "MP_mat_ps_konsol", parent=cm, bevel=0.008)
    b.panel(0.8, 0.3, 0.004, "MP_mat_ps_panel", "MP_mat_ps_konsol", pos=(0, 0, 0.222), parent=cm)
    # monitor: rumah, bezel hitam, layar menyala
    b.box(0.98, 0.56, 0.14, STEEL, pos=(0, 1.54, -0.06), bevel=0.012)
    b.box(0.95, 0.53, 0.012, BLK, pos=(0, 1.54, 0.016), bevel=0.004, seg=1)
    b.panel(0.9, 0.48, 0.002, "MP_mat_ps_layar", BLK, pos=(0, 1.54, 0.0225))
    # header PRINTING STATION
    b.box(0.98, 0.16, 0.15, "MP_mat_ps_rumah_gelap", pos=(0, 1.9, -0.06), bevel=0.006)
    b.panel(0.96, 0.14, 0.002, "MP_mat_ps_header", "MP_mat_ps_rumah_gelap", pos=(0, 1.9, 0.016))
    return b.to_mesh(mats)


# ---------------------------------------------------------------------------
# 4. Papan biru berdiri (props.js buildBlueRuleSign)
#    Papan dua sisi (tulisan di depan dan belakang), tepi cokelat seperti
#    border tekstur, braket ke tiang, kaki dengan bantalan karet.
# ---------------------------------------------------------------------------
def build_blue_sign(mats):
    b = MeshBuilder("MP_mesh_papan_biru", seed=404)
    BLK = "MP_mat_hitam"
    sw, sh, leg_h = 0.92, 0.72, 1.1
    pad = 0.006
    for lx in (-sw / 2 - 0.025, sw / 2 + 0.025):
        b.box(0.04, leg_h - pad, 0.04, BLK, pos=(lx, pad + (leg_h - pad) / 2, 0), bevel=0.004, seg=1)
        b.box(0.044, 0.008, 0.044, "MP_mat_karet_hitam", pos=(lx, leg_h + 0.004, 0), bevel=0.003, seg=1)
        b.box(0.05, 0.03, 0.34, BLK, pos=(lx, pad + 0.015, 0), bevel=0.004, seg=1)
        for fz in (-0.15, 0.15):
            b.box(0.05, pad, 0.04, "MP_mat_karet_hitam", pos=(lx, pad / 2, fz))
        for by in (0.72 - 0.25, 0.72 + 0.25):  # braket papan ke tiang
            bx = (sw / 2 + 0.0075) * (1 if lx > 0 else -1)
            b.box(0.02, 0.05, 0.03, BLK, pos=(bx, by, 0), bevel=0.002, seg=1)
    b.panel(sw, sh, 0.02, "MP_mat_papan_biru", "MP_mat_bingkai_coklat", "MP_mat_papan_biru",
            pos=(0, 0.72, 0))
    return b.to_mesh(mats)


# ---------------------------------------------------------------------------
# 5. Papan PERHATIAN + alarm (props.js createProps bagian 4)
# ---------------------------------------------------------------------------
# Drum tangga sesungguhnya di building.js buildStaircase (bukan curvedDrumRadius
# 1,85 di layoutSpec): pusat (12,75, 1,5), r 1,68. Papan #1 dilengkungkan
# mengikuti drum ini supaya jarak ke dinding seragam (sekitar 1,9 cm).
DRUM_BUILDING = (12.75, 1.5, 1.68)


def _screws(b, w, h, t, bend_r=None, y0=0.0, inset=0.03):
    """Kepala sekrup di empat sudut muka depan pelat (ikut lengkungan bila ada)."""
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (w / 2 - inset), y0 + sy * (h / 2 - inset)
            z = t / 2 + 0.0015
            ry = 0.0
            if bend_r:
                phi = x / bend_r
                r = bend_r + z
                x, z, ry = r * math.sin(phi), r * math.cos(phi) - bend_r, phi
            b.cylinder(0.007, 0.007, 0.003, "MP_mat_baja", seg=10,
                       parent=t_mat((x, y, z), (0, ry, 0)) @ t_mat((0, 0, 0), (math.pi / 2, 0, 0)))


def build_perhatian_double(mats, bend_r=None):
    b = MeshBuilder("MP_mesh_papan_perhatian_ganda", seed=505)
    w, h, t = 1.15, 0.72, 0.02
    for y, mat in ((0.38, "MP_mat_perhatian_atas"), (-0.38, "MP_mat_perhatian_bawah")):
        b.panel(w, h, t, mat, "MP_mat_perhatian_tepi", segs=24, bend_r=bend_r, pos=(0, y, 0))
        _screws(b, w, h, t, bend_r, y0=y)
    return b.to_mesh(mats)


def build_perhatian_single(mats):
    b = MeshBuilder("MP_mesh_papan_perhatian_tunggal", seed=506)
    w, h, t = 1.05, 0.68, 0.02
    b.panel(w, h, t, "MP_mat_perhatian_bawah", "MP_mat_perhatian_tepi")
    _screws(b, w, h, t)
    return b.to_mesh(mats)


# offset lokal (Three) dari pusat papan PERHATIAN #1 (props.js)
ALARM_BEL_OFFSET = (0.75, 0.45, 0.03)
ALARM_CALLPOINT_OFFSET = (0.75, -0.25, 0.025)


def build_alarm_bell(mats):
    """Bel alarm; muka belakang di z = 0 (menempel dinding)."""
    b = MeshBuilder("MP_mesh_alarm_bel", seed=607)
    R = "MP_mat_alarm_merah"
    b.cylinder(0.04, 0.042, 0.018, R, seg=20, pos=(0, 0, 0.009), rot=(math.pi / 2, 0, 0))
    b.sphere(0.055, R, seg=24, rings=12, pos=(0, 0, 0.02), scale=(1, 1, 0.5))
    b.cylinder(0.006, 0.006, 0.012, "MP_mat_baja", seg=10, pos=(0, 0, 0.05), rot=(math.pi / 2, 0, 0))
    b.box(0.016, 0.03, 0.02, "MP_mat_hitam", pos=(0, -0.058, 0.012), bevel=0.002, seg=1)
    return b.to_mesh(mats)


def build_alarm_callpoint(mats):
    """Call point (manual alarm), muka belakang di z = 0."""
    b = MeshBuilder("MP_mesh_alarm_callpoint", seed=608)
    b.box(0.1, 0.1, 0.045, "MP_mat_alarm_merah", pos=(0, 0, 0.0225), bevel=0.005)
    b.panel(0.06, 0.06, 0.002, "MP_mat_putih_polos", "MP_mat_putih_polos", pos=(0, 0.004, 0.046))
    b.box(0.03, 0.006, 0.004, "MP_mat_hitam", pos=(0, -0.038, 0.046))
    return b.to_mesh(mats)


def drum_radius_at(sign_pos):
    dx, dz, _ = DRUM_BUILDING
    return math.hypot(sign_pos[0] - dx, sign_pos[2] - dz)


def drum_mount(sign_pos, sign_rot_y, offset):
    """Letakkan perangkat kecil di permukaan drum pada sudut yang sama dengan
    offset tangensial props.js. Mengembalikan (posisi Three, rotY)."""
    r = DRUM_BUILDING[2]
    sx, sy, sz = sign_pos
    r0 = drum_radius_at(sign_pos)
    phi = offset[0] / r0
    rr = r + 0.002
    lx, lz = rr * math.sin(phi), rr * math.cos(phi) - r0   # ruang lokal papan
    c, s = math.cos(sign_rot_y), math.sin(sign_rot_y)
    wx = sx + lx * c + lz * s
    wz = sz - lx * s + lz * c
    return (wx, sy + offset[1], wz), sign_rot_y + phi


# ---------------------------------------------------------------------------
# 6. Lemari display dinding (props.js createProps bagian 2)
#    Kode asli: kotak putih pejal. Di sini rangka berongga, papan belakang
#    kayu lapis, dua kaca geser berbingkai aluminium, rak kaca, dan lampu
#    neon dengan tutup ujung. Ukuran luar tetap w x h x d dari spec.
# ---------------------------------------------------------------------------
def build_display_cabinet(c, mats):
    w, h, d = c["w"], c["h"], c["d"]
    t = 0.03
    b = MeshBuilder("MP_mesh_lemari_display", seed=707)
    W, AL, GL = "MP_mat_kabinet_putih", "MP_mat_baja", "MP_mat_lemari_glass"
    b.box(w, t, d, W, pos=(0, h / 2 - t / 2, 0), bevel=0.004)
    b.box(w, t, d, W, pos=(0, -h / 2 + t / 2, 0), bevel=0.004)
    b.box(t, h - 2 * t, d, W, pos=(-w / 2 + t / 2, 0, 0), bevel=0.003)
    b.box(t, h - 2 * t, d, W, pos=(w / 2 - t / 2, 0, 0), bevel=0.003)
    b.box(w - 2 * t, h - 2 * t, 0.012, W, pos=(0, 0, -d / 2 + 0.006))
    b.box(w - 0.1, h - 0.1, 0.012, "MP_mat_kayu_terang", pos=(0, 0, -d / 2 + 0.018), bevel=0.002, seg=1)
    # rel aluminium atas/bawah dan dua kaca geser
    for y in (h / 2 - t - 0.008, -h / 2 + t + 0.008):
        b.box(w - 2 * t, 0.016, 0.03, AL, pos=(0, y, d / 2 - 0.02), bevel=0.002, seg=1)
    pane_w = (w - 2 * t) / 2 + 0.04
    pane_h = h - 2 * t - 0.03
    for px, pz in ((-(w - 2 * t) / 4 + 0.02, d / 2 - 0.012),
                   ((w - 2 * t) / 4 - 0.02, d / 2 - 0.028)):
        b.box(pane_w - 0.024, pane_h - 0.024, 0.005, GL, pos=(px, 0, pz))
        for sx in (-1, 1):
            b.box(0.012, pane_h, 0.01, AL, pos=(px + sx * (pane_w / 2 - 0.006), 0, pz), bevel=0.002, seg=1)
        for sy in (-1, 1):
            b.box(pane_w, 0.012, 0.01, AL, pos=(px, sy * (pane_h / 2 - 0.006), pz), bevel=0.002, seg=1)
    # rak kaca di tengah
    b.box(w - 2 * t - 0.01, 0.006, d - 0.09, GL, pos=(0, 0.02, -0.02))
    # lampu neon + tutup ujung
    tube_l = w - 0.4
    b.cylinder(0.015, 0.015, tube_l, "MP_mat_lampu_neon", seg=10, pos=(0, -h * 0.28, 0.02),
               rot=(0, 0, math.pi / 2))
    for sx in (-1, 1):
        b.box(0.03, 0.04, 0.04, W, pos=(sx * (tube_l / 2 + 0.015), -h * 0.28, 0.02), bevel=0.003, seg=1)
    return b.to_mesh(mats)


# ---------------------------------------------------------------------------
# 7. Tanaman pot (props.js buildPottedPlant)
#    medium: pot putih bersegi 8 terpilin + lidah mertua (11 daun, tinggi dan
#            jari-jari mengikuti rumus kode asli)
#    tall  : pot abu berusuk + Dracaena 4 batang (tinggi dan kemiringan dari kode)
# ---------------------------------------------------------------------------
def _sm(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def _rot_about(v, axis, ang):
    """Rodrigues: putar vektor v di sekitar sumbu (unit) sebesar ang."""
    axis = axis.normalized()
    return (v * math.cos(ang) + axis.cross(v) * math.sin(ang)
            + axis * axis.dot(v) * (1 - math.cos(ang)))


def _snake_blade(b, x, y0, z, height, width, yaw, lean0, curl, twist, cup, rows=10):
    """Satu daun lidah mertua: pita tegak melengkung keluar, cekung, ujung runcing."""
    up = Vector((0, 1, 0))
    f = Vector((math.cos(yaw), 0, math.sin(yaw)))
    side0 = Vector((-math.sin(yaw), 0, math.cos(yaw)))
    cols = (0.0, 0.25, 0.5, 0.75, 1.0)
    c = Vector((x, y0, z))
    ds = height / rows
    grid, uvs = [], []
    for i in range(rows + 1):
        t = i / rows
        a = lean0 + curl * t * t
        d = (f * math.sin(a) + up * math.cos(a)).normalized()
        side = _rot_about(side0, d, twist * t)
        n = side.cross(d).normalized()
        w = width * (0.55 + 0.45 * _sm(0.0, 0.35, t)) * (1 - _sm(0.62, 1.0, t)) ** 0.8
        row = []
        for u in cols:
            k = (u - 0.5) * 2
            row.append(c + side * (u - 0.5) * w + n * cup * w * k * k)
        grid.append(row)
        uvs.append([(u, t) for u in cols])
        c = c + d * ds
    b.grid_surface(grid, uvs, "MP_mat_lidah_mertua", expect=f)


def build_plant_medium(mats):
    b = MeshBuilder("MP_mesh_tanaman_medium", seed=701)
    # pot bersegi 8, terpilin 22,5 derajat dari bawah ke atas (rim tebal 1,4 cm)
    h = 0.28
    b.lathe([(0.0, 0.0), (0.105, 0.0), (0.11, 0.008), (0.15, h - 0.004), (0.151, h),
             (0.137, h), (0.133, h - 0.035)], "MP_mat_pot_putih", seg=8, smooth=False,
            twist=(math.pi / 8) / h)
    soil_y = h - 0.035
    b.lathe([(0.134, soil_y), (0.06, soil_y + 0.006), (0.0, soil_y + 0.008)], "MP_mat_tanah", seg=16)
    for _ in range(8):
        a, r = b.rng.random() * 6.283, 0.05 + b.rng.random() * 0.07
        b.sphere(0.007 + b.rng.random() * 0.005, "MP_mat_kerikil", seg=6, rings=4,
                 pos=(math.cos(a) * r, soil_y + 0.006, math.sin(a) * r), scale=(1, 0.6, 1.2),
                 rot=(0, b.rng.random() * 3, 0))
    n = 11
    for i in range(n):
        ang = (i / n) * math.pi * 2 + (i % 2) * 0.25
        r = 0.03 + (i % 3) * 0.025
        hh = 0.42 + (i % 4) * 0.12
        _snake_blade(b, math.cos(ang) * r, soil_y, math.sin(ang) * r, hh,
                     width=0.058 + b.rng.random() * 0.018, yaw=ang + b.jitter(0.3),
                     lean0=0.04 + r * 2.2 + b.jitter(0.04), curl=0.12 + b.rng.random() * 0.25,
                     twist=b.jitter(0.7), cup=0.18 + b.rng.random() * 0.1)
    return b.to_mesh(mats)


def _dracaena_leaf(b, parent, p0, yaw, el0, length, width, droop, variant, rows=6):
    up = Vector((0, 1, 0))
    f = Vector((math.cos(yaw), 0, math.sin(yaw)))
    side = Vector((-math.sin(yaw), 0, math.cos(yaw)))
    cols = (0.0, 0.5, 1.0)
    c = Vector(p0)
    ds = length / rows
    grid, uvs = [], []
    for i in range(rows + 1):
        t = i / rows
        el = el0 - droop * t ** 1.5
        d = (f * math.cos(el) + up * math.sin(el)).normalized()
        n = d.cross(side).normalized() if d.cross(side).y >= 0 else side.cross(d).normalized()
        w = width * max(0.0, math.sin(math.pi * (0.12 + 0.88 * t))) ** 0.7
        row = []
        for u in cols:
            k = 1 - abs(u - 0.5) * 2              # tulang daun terlipat (V)
            row.append(c + side * (u - 0.5) * w + n * 0.18 * w * k)
        grid.append(row)
        uvs.append([(u * 0.5 + 0.5 * variant, t) for u in cols])
        c = c + d * ds
    b.grid_surface(grid, uvs, "MP_mat_daun_dracaena", parent=parent, expect=Vector((0, 1, 0)))


def build_plant_tall(mats):
    b = MeshBuilder("MP_mesh_tanaman_tall", seed=702)
    h = 0.34
    ribs = lambda a: 1.0 + 0.022 * math.cos(16 * a)  # noqa: E731
    b.lathe([(0.0, 0.0), (0.135, 0.0), (0.14, 0.01), (0.18, h - 0.02), (0.186, h),
             (0.168, h), (0.163, h - 0.03)], "MP_mat_pot_abu", seg=48, radial=ribs)
    soil_y = h - 0.03
    b.lathe([(0.164, soil_y), (0.08, soil_y + 0.008), (0.0, soil_y + 0.01)], "MP_mat_tanah", seg=20)
    for _ in range(10):
        a, r = b.rng.random() * 6.283, 0.05 + b.rng.random() * 0.09
        b.sphere(0.008 + b.rng.random() * 0.006, "MP_mat_kerikil", seg=6, rings=4,
                 pos=(math.cos(a) * r, soil_y + 0.008, math.sin(a) * r), scale=(1, 0.6, 1.2))
    stems = [(0, 0, 1.55, 0.05, -0.04), (-0.05, 0.04, 1.25, -0.1, 0.08),
             (0.06, -0.03, 1.05, 0.08, -0.12), (-0.03, -0.05, 0.85, -0.08, -0.06)]
    golden = math.radians(137.5)
    for si, (sx, sz, sh, tx, tz) in enumerate(stems):
        P = t_mat((sx, soil_y, sz), (tx, 0, tz))
        # batang beruas: 6 segmen dengan cincin bekas daun
        nseg = 6
        for k in range(nseg):
            y0 = sh * k / nseg
            r0 = 0.014 - 0.004 * k / nseg
            b.cylinder(r0 - 0.0007, r0, sh / nseg, "MP_mat_batang", seg=7,
                       pos=(0, y0 + sh / nseg / 2, 0), parent=P)
            b.cylinder(r0 + 0.0015, r0 + 0.0015, 0.005, "MP_mat_batang", seg=7,
                       pos=(0, y0 + sh / nseg, 0), parent=P)
        # daun spiral di setengah atas, makin rapat dan tegak ke pucuk
        nleaf = 26
        for k in range(nleaf):
            t = k / (nleaf - 1)
            y = sh * (0.4 + 0.6 * t ** 0.65)
            yaw = k * golden + si * 1.3
            el0 = math.radians(10 + 65 * t) + b.jitter(0.15)
            ln = (0.27 - 0.09 * t) * (0.9 + b.rng.random() * 0.2)
            _dracaena_leaf(b, P, (0, y, 0), yaw, el0, ln, 0.04 * (0.85 + b.rng.random() * 0.3),
                           droop=math.radians(75 - 55 * t), variant=(k + si) % 2)
        # pucuk: roset daun muda tegak
        for k in range(7):
            _dracaena_leaf(b, P, (0, sh, 0), k * golden + si, math.radians(68 + b.jitter(8)),
                           0.13 + b.rng.random() * 0.05, 0.03, droop=math.radians(15),
                           variant=(k + si + 1) % 2, rows=4)
    return b.to_mesh(mats)


# ---------------------------------------------------------------------------
# 8. Aksesori meja (props.js buildTableAccessory), origin = permukaan meja
# ---------------------------------------------------------------------------
def build_laptop_set(mats):
    b = MeshBuilder("MP_mesh_laptop_set", seed=801)
    AL, BLK = "MP_mat_laptop_alu", "MP_mat_hitam"
    # badan laptop (posisi dan ukuran dari kode: 0,32 x 0,015 x 0,22 di (-0,18, -, 0,05))
    b.box(0.32, 0.015, 0.22, AL, pos=(-0.18, 0.0075, 0.05), bevel=0.005)
    b.panel(0.3, 0.205, 0.001, "MP_mat_laptop_keyboard", AL, pos=(-0.18, 0.0155, 0.055),
            rot=(-math.pi / 2, 0, 0))
    # layar berengsel di tepi belakang, miring ke belakang 0,22 rad (kode)
    H = t_mat((-0.18, 0.0145, -0.058), (-0.22, 0, 0))
    b.box(0.32, 0.21, 0.006, AL, pos=(0, 0.106, -0.003), parent=H, bevel=0.003, seg=1)
    b.box(0.312, 0.2, 0.0015, BLK, pos=(0, 0.107, 0.0006), parent=H)
    b.panel(0.29, 0.18, 0.0008, "MP_mat_laptop_layar", BLK, pos=(0, 0.11, 0.0017), parent=H)
    b.cylinder(0.005, 0.005, 0.26, AL, seg=10, pos=(0, 0.0, 0.0), rot=(0, 0, math.pi / 2), parent=H)
    # buku tulis tertutup + pena di atasnya
    NB = t_mat((0.22, 0.0, 0.08), (0, 0.18, 0))
    b.box(0.2, 0.002, 0.26, "MP_mat_kertas", pos=(0, 0.001, 0), parent=NB, bevel=0.0008, seg=1)
    b.box(0.195, 0.012, 0.255, "MP_mat_kertas_isi", pos=(0, 0.008, 0.001), parent=NB)
    b.box(0.2, 0.002, 0.26, "MP_mat_kertas", pos=(0, 0.015, 0), parent=NB, bevel=0.0008, seg=1)
    b.cylinder(0.0045, 0.0045, 0.13, "MP_mat_pena", seg=8, pos=(0.03, 0.0205, 0.0),
               rot=(math.pi / 2, 0.35, 0), parent=NB)
    b.cone(0.0045, 0.012, "MP_mat_hitam", seg=8, pos=(0.03 + math.sin(0.35) * 0.071, 0.0205,
                                                    math.cos(0.35) * 0.071),
           rot=(math.pi / 2, 0.35, 0), parent=NB)
    # tumbler (kode: r 0,036/0,032, tinggi 0,16 di (0,42, -, -0,12))
    b.lathe([(0.0, 0.0), (0.029, 0.0), (0.032, 0.004), (0.036, 0.134), (0.0355, 0.138)],
            "MP_mat_tumbler", seg=24, pos=(0.42, 0, -0.12))
    b.lathe([(0.0355, 0.138), (0.037, 0.14), (0.037, 0.157), (0.034, 0.16), (0.0, 0.161)],
            "MP_mat_hitam", seg=24, pos=(0.42, 0, -0.12))
    return b.to_mesh(mats)


BOTTLE = [(0.0, 0.003), (0.024, 0.0), (0.03, 0.004), (0.032, 0.018), (0.0313, 0.045),
          (0.0318, 0.055), (0.032, 0.13), (0.0295, 0.152), (0.022, 0.17), (0.0155, 0.182),
          (0.0135, 0.19), (0.0148, 0.192), (0.0135, 0.195), (0.013, 0.2)]


def build_bottle_set(mats):
    b = MeshBuilder("MP_mesh_botol_set", seed=802)
    for i, (bx, bz) in enumerate(((-0.22, 0.05), (0.14, -0.08))):
        P = t_mat((bx, 0, bz), (0, b.rng.random() * 6.28, 0))
        b.lathe(BOTTLE, "MP_mat_botol_glass", seg=20, parent=P)
        b.lathe([(0.0322, 0.06), (0.0322, 0.122)], "MP_mat_botol_label", seg=24, parent=P)
        b.lathe([(0.0136, 0.198), (0.0146, 0.2), (0.0146, 0.221), (0.012, 0.2235), (0.0, 0.224)],
                "MP_mat_tutup_biru", seg=32, parent=P, radial=lambda a: 1 + 0.04 * max(0, math.cos(40 * a)))
    return b.to_mesh(mats)


# ---------------------------------------------------------------------------
# 9. Kucing (props.js buildCat): badan + kepala terpisah (pivot di leher)
# ---------------------------------------------------------------------------
CAT_HEAD_POS = (0.0, 0.195, 0.175)      # pusat grup kepala di kode asli
CAT_HEAD_ROT = (0.06, 0.08, -0.04)
CAT_NECK = (0.0, 0.15, 0.115)           # pivot leher (ruang lokal kucing, Three)


def build_cat_body(mats):
    W_, T_, D_ = "MP_mat_bulu_putih", "MP_mat_bulu_taupe", "MP_mat_bulu_coklat"
    b = MeshBuilder("MP_mesh_kucing_badan")
    b.sphere(0.14, W_, seg=16, rings=12, pos=(0, 0.095, -0.02), scale=(0.92, 0.72, 1.55))
    b.sphere(0.125, T_, seg=14, rings=10, pos=(-0.005, 0.118, -0.06), scale=(0.86, 0.58, 1.28))
    b.sphere(0.095, W_, seg=12, rings=10, pos=(0, 0.095, 0.13), scale=(0.95, 0.9, 0.85))
    for px in (-0.052, 0.052):
        b.sphere(0.036, W_, seg=10, rings=8, pos=(px, 0.024, 0.165), scale=(0.88, 0.55, 1.35))
    tail = [
        (0.03, 0.038, -0.24, 0.026, D_), (0.095, 0.034, -0.22, 0.025, T_),
        (0.135, 0.032, -0.15, 0.024, D_), (0.145, 0.03, -0.06, 0.022, D_),
        (0.132, 0.028, 0.02, 0.019, T_), (0.105, 0.026, 0.08, 0.016, D_),
    ]
    for x, y, z, r, m in tail:
        b.sphere(r, m, seg=8, rings=8, pos=(x, y, z))
    return b.to_mesh(mats)


def build_cat_head(mats):
    """Geometri kepala relatif terhadap pivot leher."""
    W_, T_, D_ = "MP_mat_bulu_putih", "MP_mat_bulu_taupe", "MP_mat_bulu_coklat"
    P_ = "MP_mat_kucing_pink"
    neck = Vector(CAT_NECK)
    head = t_mat(Vector(CAT_HEAD_POS) - neck, CAT_HEAD_ROT)
    b = MeshBuilder("MP_mesh_kucing_kepala")
    b.sphere(0.088, W_, seg=14, rings=12, parent=head, scale=(1.06, 0.92, 0.98))
    b.sphere(0.042, W_, seg=10, rings=8, parent=head, pos=(0, -0.022, 0.072), scale=(1.15, 0.78, 0.9))
    b.sphere(0.011, P_, seg=8, rings=8, parent=head, pos=(0, -0.01, 0.108), scale=(1.2, 0.85, 0.7))
    b.sphere(0.052, D_, seg=10, rings=8, parent=head, pos=(0.042, 0.034, 0.032), scale=(0.85, 0.85, 0.85))
    for ex in (-0.036, 0.036):
        b.sphere(0.015, "MP_mat_kucing_mata", seg=10, rings=8, parent=head,
                 pos=(ex, 0.012, 0.08), scale=(1.05, 0.95, 0.55))
        b.sphere(0.008, "MP_mat_kucing_pupil", seg=8, rings=8, parent=head,
                 pos=(ex, 0.012, 0.085), scale=(0.5, 1.15, 0.55))
    for ex, rz, outer in ((-0.054, 0.28, T_), (0.054, -0.28, D_)):
        b.cone(0.032, 0.068, outer, seg=4, parent=head, pos=(ex, 0.082, -0.005),
               rot=(0.12, math.pi / 4, rz), smooth=False)
        b.cone(0.018, 0.044, P_, seg=3, parent=head, pos=(ex, 0.078, 0.007),
               rot=(0.18, 0, rz), smooth=False)
    return b.to_mesh(mats)
