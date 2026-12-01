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
# ---------------------------------------------------------------------------
def build_printing_station(mats):
    b = MeshBuilder("MP_mesh_printing_station")
    for wx, wz in ((-0.36, -0.22), (0.36, -0.22), (-0.36, 0.22), (0.36, 0.22)):
        b.cylinder(0.03, 0.03, 0.025, "MP_mat_hitam", seg=12, pos=(wx, 0.03, wz),
                   rot=(0, 0, math.pi / 2))
    b.box(0.86, 0.86, 0.56, "MP_mat_kabinet_putih", pos=(0, 0.49, 0))
    for sx in (-0.435, 0.435):
        b.box(0.03, 1.12, 0.54, "MP_mat_teal", pos=(sx, 0.62, 0))
    b.box(0.82, 0.58, 0.02, "MP_mat_ps_panel_bawah", pos=(0, 0.36, 0.285))
    b.box(0.84, 0.34, 0.44, "MP_mat_ps_konsol", pos=(0, 1.04, 0.04), rot=(-0.35, 0, 0))
    b.box(0.98, 0.56, 0.14, "MP_mat_baja", pos=(0, 1.54, -0.06))
    b.plane(0.9, 0.48, "MP_mat_ps_layar", pos=(0, 1.54, 0.015))
    b.box(0.98, 0.16, 0.15, "MP_mat_ps_header", pos=(0, 1.9, -0.06))
    return b.to_mesh(mats)


# ---------------------------------------------------------------------------
# 4. Papan biru berdiri (props.js buildBlueRuleSign)
# ---------------------------------------------------------------------------
def build_blue_sign(mats):
    b = MeshBuilder("MP_mesh_papan_biru")
    sw, sh, leg_h = 0.92, 0.72, 1.1
    for lx in (-sw / 2 - 0.025, sw / 2 + 0.025):
        b.box(0.04, leg_h, 0.04, "MP_mat_hitam", pos=(lx, leg_h / 2, 0))
        b.box(0.05, 0.03, 0.34, "MP_mat_hitam", pos=(lx, 0.015, 0))
    b.box(sw, sh, 0.035, "MP_mat_papan_biru", pos=(0, 0.72, 0))
    return b.to_mesh(mats)


# ---------------------------------------------------------------------------
# 5. Papan PERHATIAN + alarm (props.js createProps bagian 4)
# ---------------------------------------------------------------------------
def build_perhatian_double(mats):
    b = MeshBuilder("MP_mesh_papan_perhatian_ganda")
    b.box(1.15, 0.72, 0.02, "MP_mat_perhatian_atas", pos=(0, 0.38, 0))
    b.box(1.15, 0.72, 0.02, "MP_mat_perhatian_bawah", pos=(0, -0.38, 0))
    return b.to_mesh(mats)


def build_perhatian_single(mats):
    b = MeshBuilder("MP_mesh_papan_perhatian_tunggal")
    b.box(1.05, 0.68, 0.02, "MP_mat_perhatian_bawah")
    return b.to_mesh(mats)


# offset lokal (Three) dari pusat papan PERHATIAN #1
ALARM_BEL_OFFSET = (0.75, 0.45, 0.03)
ALARM_CALLPOINT_OFFSET = (0.75, -0.25, 0.025)


def build_alarm_bell(mats):
    b = MeshBuilder("MP_mesh_alarm_bel")
    b.cylinder(0.055, 0.055, 0.05, "MP_mat_alarm_merah", seg=16, rot=(math.pi / 2, 0, 0))
    return b.to_mesh(mats)


def build_alarm_callpoint(mats):
    b = MeshBuilder("MP_mesh_alarm_callpoint")
    b.box(0.1, 0.1, 0.045, "MP_mat_alarm_merah")
    return b.to_mesh(mats)


# ---------------------------------------------------------------------------
# 6. Lemari display dinding (props.js createProps bagian 2)
#    Kode asli: kotak putih pejal; di sini dibuat sebagai rangka berongga
#    supaya kaca dan papan kayu belakang terlihat.
# ---------------------------------------------------------------------------
def build_display_cabinet(c, mats):
    w, h, d = c["w"], c["h"], c["d"]
    t = 0.03
    b = MeshBuilder("MP_mesh_lemari_display")
    W = "MP_mat_kabinet_putih"
    b.box(w, t, d, W, pos=(0, h / 2 - t / 2, 0))
    b.box(w, t, d, W, pos=(0, -h / 2 + t / 2, 0))
    b.box(t, h - 2 * t, d, W, pos=(-w / 2 + t / 2, 0, 0))
    b.box(t, h - 2 * t, d, W, pos=(w / 2 - t / 2, 0, 0))
    b.box(w, h, 0.012, W, pos=(0, 0, -d / 2 + 0.006))
    b.box(w - 0.1, h - 0.1, 0.04, "MP_mat_kayu_terang", pos=(0, 0, -d / 2 + 0.04))
    b.box(w - 0.1, h - 0.1, 0.015, "MP_mat_lemari_glass", pos=(0, 0, d / 2 - 0.01))
    b.cylinder(0.015, 0.015, w - 0.4, "MP_mat_lampu_neon", seg=8,
               pos=(0, -h * 0.28, 0.02), rot=(0, 0, math.pi / 2))
    return b.to_mesh(mats)


# ---------------------------------------------------------------------------
# 7. Tanaman pot (props.js buildPottedPlant)
# ---------------------------------------------------------------------------
def build_plant_medium(mats):
    b = MeshBuilder("MP_mesh_tanaman_medium")
    b.cylinder(0.15, 0.11, 0.28, "MP_mat_pot_putih", seg=8, pos=(0, 0.14, 0), smooth=False)
    n = 11
    for i in range(n):
        ang = (i / n) * math.pi * 2 + (i % 2) * 0.25
        r = 0.03 + (i % 3) * 0.025
        h = 0.42 + (i % 4) * 0.12
        mat = "MP_mat_lidah_mertua_tepi" if i % 3 == 0 else "MP_mat_lidah_mertua"
        b.cone(0.032, h, mat, seg=4,
               pos=(math.cos(ang) * r, 0.24 + h / 2, math.sin(ang) * r),
               rot=((0.12 if i % 2 else -0.1), ang, (i % 3 - 1) * 0.14),
               scale=(1.1, 1, 0.18), smooth=False)
    return b.to_mesh(mats)


def build_plant_tall(mats):
    b = MeshBuilder("MP_mesh_tanaman_tall")
    b.cylinder(0.18, 0.14, 0.34, "MP_mat_pot_abu", seg=16, pos=(0, 0.17, 0))
    b.cylinder(0.165, 0.165, 0.03, "MP_mat_tanah", seg=14, pos=(0, 0.33, 0))
    stems = [
        (0, 0, 1.55, 0.05, -0.04),
        (-0.05, 0.04, 1.25, -0.1, 0.08),
        (0.06, -0.03, 1.05, 0.08, -0.12),
        (-0.03, -0.05, 0.85, -0.08, -0.06),
    ]
    for sx, sz, sh, tx, tz in stems:
        b.cylinder(0.01, 0.014, sh, "MP_mat_batang", seg=6,
                   pos=(sx, 0.32 + sh / 2, sz), rot=(tx, 0, tz))
        for k in range(10):
            y = 0.55 + (k / 10) * (sh - 0.25)
            ang = k * 2.1
            mat = "MP_mat_daun_gelap" if k % 2 == 0 else "MP_mat_daun_terang"
            b.cone(0.035, 0.22, mat, seg=4,
                   pos=(sx + math.cos(ang) * 0.07, y, sz + math.sin(ang) * 0.07),
                   rot=(1.15, ang, 0), scale=(1, 1, 0.22), smooth=False)
    return b.to_mesh(mats)


# ---------------------------------------------------------------------------
# 8. Aksesori meja (props.js buildTableAccessory), origin = permukaan meja
# ---------------------------------------------------------------------------
def build_laptop_set(mats):
    b = MeshBuilder("MP_mesh_laptop_set")
    b.box(0.32, 0.015, 0.22, "MP_mat_baja", pos=(-0.18, 0.0075, 0.05))
    b.box(0.32, 0.21, 0.012, "MP_mat_hitam", pos=(-0.18, 0.11, -0.055), rot=(-0.22, 0, 0))
    # layar sedikit di depan bingkai (kode asli 0.007 m, dinaikkan agar tidak z-fighting)
    b.plane(0.29, 0.18, "MP_mat_laptop_layar", pos=(-0.18, 0.11, -0.048), rot=(-0.22, 0, 0))
    b.box(0.2, 0.016, 0.26, "MP_mat_kertas", pos=(0.22, 0.008, 0.08), rot=(0, 0.18, 0))
    b.cylinder(0.036, 0.032, 0.16, "MP_mat_tumbler", seg=12, pos=(0.42, 0.08, -0.12))
    return b.to_mesh(mats)


def build_bottle_set(mats):
    b = MeshBuilder("MP_mesh_botol_set")
    for bx, bz in ((-0.22, 0.05), (0.14, -0.08)):
        b.cylinder(0.032, 0.032, 0.2, "MP_mat_botol_glass", seg=12, pos=(bx, 0.1, bz))
        b.cylinder(0.014, 0.014, 0.025, "MP_mat_tutup_biru", seg=10, pos=(bx, 0.21, bz))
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
