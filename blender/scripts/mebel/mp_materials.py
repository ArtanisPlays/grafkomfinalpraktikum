"""Definisi material paket 4 (Principled BSDF sederhana).

Warna ditulis dalam hex sRGB (sama seperti materials.js / props.js) lalu
dikonversi ke linear untuk Blender. Tahap blockout hanya memakai warna,
roughness, dan metallic. Tekstur ditambahkan di tahap detail.
"""

import bpy


def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(h, alpha=1.0):
    r, g, b = (h >> 16) & 255, (h >> 8) & 255, h & 255
    return (srgb_to_linear(r / 255), srgb_to_linear(g / 255), srgb_to_linear(b / 255), alpha)


# nama: (warna, roughness, metallic, opsi)
MATERIALS = {
    # mebel
    "MP_mat_kayu_gelap": (0xFFFFFF, 0.62, 0.0, {}),  # warna dari tekstur
    "MP_mat_laminasi_putih": (0xFFFFFF, 0.36, 0.0, {}),  # warna dari tekstur
    "MP_mat_baja_putih": (0xFFFFFF, 0.48, 0.25, {}),  # warna dari tekstur
    "MP_mat_karet_hitam": (0x1A1A1A, 0.85, 0.0, {}),
    # printing station (material bertulisan: warna dasar putih, warna dari tekstur)
    "MP_mat_kabinet_putih": (0xFFFFFF, 0.50, 0.10, {}),
    "MP_mat_teal": (0x38A3B8, 0.42, 0.10, {}),
    "MP_mat_hitam": (0x1C2026, 0.42, 0.55, {}),
    "MP_mat_baja": (0xB4BCC4, 0.42, 0.70, {}),
    "MP_mat_ps_bawah": (0xFFFFFF, 0.45, 0.0, {}),
    "MP_mat_ps_panel": (0xFFFFFF, 0.40, 0.0, {}),
    "MP_mat_ps_konsol": (0x1E293B, 0.40, 0.0, {}),
    "MP_mat_ps_rumah_gelap": (0x0F172A, 0.40, 0.05, {}),
    "MP_mat_ps_header": (0xFFFFFF, 0.35, 0.0, {}),
    "MP_mat_ps_layar": (0xFFFFFF, 0.25, 0.0, {"emission": (0xFFFFFF, 0.55), "emission_tex": True}),
    # papan
    "MP_mat_papan_biru": (0xFFFFFF, 0.42, 0.05, {}),
    "MP_mat_bingkai_coklat": (0x3B2314, 0.55, 0.0, {}),
    "MP_mat_perhatian_atas": (0xFFFFFF, 0.45, 0.0, {}),
    "MP_mat_perhatian_bawah": (0xFFFFFF, 0.45, 0.0, {}),
    "MP_mat_perhatian_tepi": (0xDFB426, 0.45, 0.0, {}),
    "MP_mat_alarm_merah": (0xB91C1C, 0.40, 0.0, {}),
    "MP_mat_putih_polos": (0xF5F5F2, 0.30, 0.0, {}),
    # lemari display dinding
    "MP_mat_kayu_terang": (0xFFFFFF, 0.60, 0.0, {}),
    "MP_mat_lemari_glass": (0xCFE3EA, 0.04, 0.0, {"alpha": 0.2}),
    "MP_mat_lampu_neon": (0xFFF7E6, 0.20, 0.0, {"emission": (0xFFE9BD, 1.6)}),
    # tanaman (daun dua sisi: doubleSided di glTF)
    "MP_mat_pot_putih": (0xF3F4F1, 0.32, 0.0, {}),
    "MP_mat_pot_abu": (0x9CA3AF, 0.78, 0.0, {}),
    "MP_mat_tanah": (0x3F2E21, 0.95, 0.0, {}),
    "MP_mat_kerikil": (0xA8A29E, 0.80, 0.0, {}),
    "MP_mat_batang": (0x6E6A4C, 0.75, 0.0, {}),
    "MP_mat_daun_dracaena": (0xFFFFFF, 0.55, 0.0, {"double": True}),
    "MP_mat_lidah_mertua": (0xFFFFFF, 0.45, 0.0, {"double": True}),
    # aksesori
    "MP_mat_laptop_layar": (0xFFFFFF, 0.20, 0.0, {"emission": (0xFFFFFF, 0.75), "emission_tex": True}),
    "MP_mat_laptop_keyboard": (0xFFFFFF, 0.45, 0.3, {}),
    "MP_mat_laptop_alu": (0xA8AFB7, 0.35, 0.8, {}),
    "MP_mat_kertas": (0xFEF3C7, 0.70, 0.0, {}),
    "MP_mat_kertas_isi": (0xF5F1E6, 0.85, 0.0, {}),
    "MP_mat_pena": (0x1E3A8A, 0.40, 0.0, {}),
    "MP_mat_tumbler": (0x0F766E, 0.35, 0.3, {}),
    "MP_mat_botol_glass": (0x93C5FD, 0.08, 0.0, {"alpha": 0.55}),
    "MP_mat_botol_label": (0xFFFFFF, 0.40, 0.0, {}),
    "MP_mat_tutup_biru": (0x1D4ED8, 0.40, 0.0, {}),
    # kucing
    "MP_mat_bulu_putih": (0xF4F1EA, 0.85, 0.0, {}),
    "MP_mat_bulu_taupe": (0x8B8076, 0.88, 0.0, {}),
    "MP_mat_bulu_coklat": (0x433831, 0.86, 0.0, {}),
    "MP_mat_kucing_pink": (0xE89CA6, 0.65, 0.0, {}),
    "MP_mat_kucing_mata": (0x7EC8E3, 0.20, 0.0, {}),
    "MP_mat_kucing_pupil": (0x111827, 0.10, 0.0, {}),
}


# Ukuran satu tile tekstur dalam meter (U, V) untuk proyeksi UV metrik di
# MeshBuilder. U mengikuti sumbu terpanjang tiap balok (arah serat kayu).
TILE = {
    "MP_mat_kayu_gelap": (2.0, 0.5),
    "MP_mat_laminasi_putih": (1.2, 1.2),
    "MP_mat_baja_putih": (0.4, 0.4),
    "MP_mat_kabinet_putih": (1.0, 1.0),
    "MP_mat_kayu_terang": (1.2, 0.6),
}

# material -> (modul, fungsi generator, kekuatan normal map)
# Generator mengembalikan (gambar_warna, gambar_normal_atau_None) atau satu gambar.
TEXTURED = {
    "MP_mat_kayu_gelap": ("mp_textures", "wood_dark", 0.4),
    "MP_mat_laminasi_putih": ("mp_textures", "laminate_white", 0.25),
    "MP_mat_baja_putih": ("mp_textures", "painted_steel_white", 0.5),
    "MP_mat_kabinet_putih": ("mp_textures", "white_grime", 0.2),
    "MP_mat_kayu_terang": ("mp_textures", "plywood_light", 0.0),
    "MP_mat_ps_layar": ("mp_signs", "tex_ps_layar", 0.0),
    "MP_mat_ps_panel": ("mp_signs", "tex_ps_panel", 0.0),
    "MP_mat_ps_bawah": ("mp_signs", "tex_ps_bawah", 0.0),
    "MP_mat_ps_header": ("mp_signs", "tex_ps_header", 0.0),
    "MP_mat_lidah_mertua": ("mp_textures", "snake_leaf", 0.4),
    "MP_mat_daun_dracaena": ("mp_textures", "dracaena_leaf", 0.0),
    "MP_mat_laptop_layar": ("mp_signs", "tex_laptop_layar", 0.0),
    "MP_mat_laptop_keyboard": ("mp_signs", "tex_laptop_keyboard", 0.0),
    "MP_mat_botol_label": ("mp_signs", "tex_label_botol", 0.0),
    "MP_mat_papan_biru": ("mp_signs", "tex_papan_biru", 0.0),
    "MP_mat_perhatian_atas": ("mp_signs", "tex_perhatian_atas", 0.0),
    "MP_mat_perhatian_bawah": ("mp_signs", "tex_perhatian_bawah", 0.0),
}


def _hook_textures(mat, col_img, nrm_img, strength, emission_tex=False):
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexImage")
    tc.image = col_img
    tc.location = (-600, 300)
    nt.links.new(tc.outputs["Color"], bsdf.inputs["Base Color"])
    if emission_tex:
        nt.links.new(tc.outputs["Color"], bsdf.inputs["Emission Color"])
    if nrm_img is None:
        return
    tn = nt.nodes.new("ShaderNodeTexImage")
    tn.image = nrm_img
    tn.location = (-600, -100)
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = strength
    nm.location = (-300, -100)
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])


def build_materials():
    import importlib
    mats = {}
    for name, (color, rough, metal, opt) in MATERIALS.items():
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        alpha = opt.get("alpha", 1.0)
        bsdf.inputs["Base Color"].default_value = hex_rgba(color)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        # glTF doubleSided = backface culling mati; hanya untuk daun (pelat tipis)
        mat.use_backface_culling = not opt.get("double", False)
        if alpha < 1.0:
            bsdf.inputs["Alpha"].default_value = alpha
            mat.surface_render_method = "BLENDED"
        if "emission" in opt:
            ecol, strength = opt["emission"]
            bsdf.inputs["Emission Color"].default_value = hex_rgba(ecol)
            bsdf.inputs["Emission Strength"].default_value = strength
        mat.diffuse_color = hex_rgba(color, alpha)  # warna viewport solid
        if name in TEXTURED:
            mod, fn, strength = TEXTURED[name]
            res = getattr(importlib.import_module(mod), fn)()
            col_img, nrm_img = res if isinstance(res, tuple) else (res, None)
            _hook_textures(mat, col_img, nrm_img, strength, opt.get("emission_tex", False))
        mats[name] = mat
    return mats
