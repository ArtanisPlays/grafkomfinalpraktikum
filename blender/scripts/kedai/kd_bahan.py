"""Bahan (material) paket kedai yang dibuat di Blender.

- foto(...)  : Principled BSDF dengan tekstur foto dari blender/tekstur/kedai (hasil
               buat_tekstur.py), di-pack ke .blend dan ikut ke .glb sebagai JPEG/PNG.
- polos(...) : warna rata; memakai bahan hasil impor bila namanya sudah ada supaya jumlah
               draw call tidak bertambah.
"""

import os

import bpy

import bk_detail as D
import bk_util as U

PREFIX = "KD"
TEKSTUR = os.path.join(U.REPO, "blender", "tekstur", "kedai")


def _gambar(file, non_color=False):
    name = f"{PREFIX}_foto_{os.path.splitext(file)[0]}"
    img = bpy.data.images.get(name)
    if img is None:
        img = bpy.data.images.load(os.path.join(TEKSTUR, file))
        img.name = name
        if non_color:
            img.colorspace_settings.name = "Non-Color"
        img.pack()
    return img


def foto(base, file, rough=0.55, metal=0.0, alpha=False, decal=False, emission=0.0, double=False,
         env=None):
    """Bahan bertekstur foto. alpha: transparansi dari kanal alpha tekstur (stiker, noda)."""
    name = f"{PREFIX}_mat_{base}"
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _gambar(file)
    tex.location = (-420, 280)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emission > 0:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission
    if alpha:
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        mat.surface_render_method = "BLENDED"
    mat.use_backface_culling = not double
    mat.roughness = rough
    mat["detail_blender"] = True
    mat["tekstur_foto"] = f"blender/tekstur/kedai/{file}"
    if decal:
        mat["decal"] = True          # models.js memberi polygonOffset supaya tidak z-fighting
    if env is not None:
        mat["env_map_intensity"] = env
    return mat


def polos(base, color, rough, metal=0.0, double=False, emission=None, alpha=None, env=None):
    """Bahan warna rata; bila hasil impor sudah punya bahan bernama sama, itu yang dipakai."""
    name = f"{PREFIX}_mat_{base}"
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = D.new_material(name, color, rough, metal, double=double, emission=emission)
    if alpha is not None:
        bsdf = mat.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Alpha"].default_value = alpha
        mat.surface_render_method = "BLENDED"
        mat.diffuse_color = (*mat.diffuse_color[:3], alpha)
    if env is not None:
        mat["env_map_intensity"] = env
    return mat


class Bahan:
    """Semua bahan detail kedai (atribut = objek material Blender)."""

    def __init__(self):
        f, p = foto, polos
        # foto
        self.spanduk = {
            "exsoe": f("spanduk_exsoe", "spanduk_exsoe.jpg", 0.5),
            "waras": f("spanduk_waras", "spanduk_waras.jpg", 0.5),
            "kedai": f("spanduk_kedai", "spanduk_kedai.jpg", 0.5),
        }
        self.mozaik = f("mozaik_konter", "mozaik_konter.jpg", 0.32, env=0.8)
        self.pintu = f("pintu_kayu", "pintu_kayu.jpg", 0.5)
        self.dapur = f("pintu_dapur", "pintu_dapur.jpg", 0.7)
        self.xbanner = f("xbanner_kedai", "xbanner_kedai.jpg", 0.45)
        self.beberes = f("poster_beberes", "poster_beberes.jpg", 0.5)
        self.kertas_bantuan = f("kertas_mohon_bantuan", "kertas_mohon_bantuan.jpg", 0.7)
        self.kertas_qris = f("kertas_qris", "kertas_qris.jpg", 0.7)
        self.kertas_menu = f("kertas_menu_waras", "kertas_menu_waras.jpg", 0.7)
        self.poster_halal = f("poster_halal_tiga", "poster_halal_tiga.jpg", 0.35)
        self.kayu_kabinet = f("kayu_lapis_kabinet", "kayu_lapis_kabinet.jpg", 0.6)
        self.noda = f("noda_dinding", "noda_dinding.png", 0.9, alpha=True, decal=True)
        # polos
        self.granit = p("granit_hitam", "#121417", 0.16, 0.1, env=1.2)
        self.dinding = p("stall_wall", "#f0ede6", 0.85)
        self.kusen = p("kusen_gelap", "#2a211b", 0.55)
        self.putih = p("cat_putih", "#ecebe6", 0.6)
        self.alu = p("alu", "#bfc4c8", 0.35, 0.8)
        self.stainless = p("stainless", "#c9ccce", 0.3, 0.85)
        self.gelap = p("dark", "#1b1e22", 0.55, 0.3)
        self.kaca_etalase = p("glass_etalase", "#b9d3dc", 0.06, 0.0, alpha=0.18, env=1.6, double=True)
        self.lampu = p("lampu_etalase", "#fff1cf", 0.3, emission=("#ffcf7a", 2.2))
        self.ayam = p("fried_gold", "#c98a2e", 0.85)
        self.ayam_tua = p("fried_dark", "#a8651f", 0.85)
        self.merah = p("plastik_merah", "#c62a2a", 0.4)
        self.rice_cooker = p("rice_cooker_merah", "#7f1d1d", 0.35)
        self.kayu_rak = p("kayu_rak", "#b98a55", 0.6)
        self.jok = p("jok_oranye", "#d9722a", 0.7)
        self.plastik_hitam = p("plastik_hitam", "#22252a", 0.5)
        self.kertas = p("kertas_putih", "#f3f2ec", 0.8)
        self.mangkuk = p("bowl_blue", "#3f7fc0", 0.35)
        self.sambal = p("sambal", "#a8261a", 0.5)
        self.sayur = p("greens", "#4f8a35", 0.8)
        self.tempe = p("tempe", "#b98a4a", 0.85)
        self.telur = p("egg", "#e9c24a", 0.7)
        self.wadah = p("glass_wadah_plastik", "#e8eef0", 0.15, alpha=0.45, env=1.4)
        self.sapu = p("lid_blue", "#2760b8", 0.4)
        self.ijuk = p("paper_brown", "#b98e5c", 0.9)
        self.snack = [p("snack_merah", "#d9342b", 0.45), p("snack_kuning", "#f2c21a", 0.45),
                      p("snack_hijau", "#2f9a4a", 0.45), p("snack_ungu", "#7b3fa0", 0.45)]
        self.pvc = p("pvc", "#e9e9e4", 0.5)
        self.baja_gelap = p("steel_dark", "#2b2f33", 0.5, 0.6)
