"""Utilitas bersama paket 1-3: impor hasil dump_procedural.mjs ke Blender.

Alur:
    1. run_dump(zona)       jalankan Node, hasilkan manifest.json + buffer.bin + tex/
    2. load_dump(folder)    baca ke numpy
    3. Importer(...)        buat material dan objek per (grup, material) di koleksi paket
    4. export_glb(...)      gabungkan per material lalu ekspor glTF Binary (+Y Up)

Konversi sumbu: Blender (X, Y, Z) = Three (x, -z, y). Matriks C di bawah adalah rotasi
murni, sehingga transformasi lokal node dinamis tetap sama dengan objek Three aslinya
setelah diekspor balik ke glTF (Y atas).
"""

import json
import math
import os
import re
import shutil
import subprocess
import tempfile

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
APP = os.path.join(REPO, "praktikum-threejs-06")

C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
C_INV = C.inverted()


def log(*a):
    print("[BK]", *a, flush=True)


# ---------------------------------------------------------------------------
# Dump
# ---------------------------------------------------------------------------
def run_dump(zones, out=None):
    """Jalankan dump_procedural.mjs untuk zona tertentu, kembalikan foldernya."""
    out = out or os.path.join(tempfile.gettempdir(), "grafkom_dump_" + "_".join(zones))
    if not os.path.isdir(os.path.join(HERE, "node_modules", "@napi-rs")):
        log("memasang @napi-rs/canvas (npm install) ...")
        subprocess.run("npm install --no-audit --no-fund", cwd=HERE, shell=True, check=True)
    if not os.path.isdir(os.path.join(APP, "node_modules", "three")):
        log("memasang dependensi aplikasi (npm ci) ...")
        subprocess.run("npm ci --no-audit --no-fund", cwd=APP, shell=True, check=True)
    cmd = ["node", os.path.join(HERE, "dump_procedural.mjs"), out, ",".join(zones)]
    res = subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, "GRAFKOM_REPO": REPO})
    if res.returncode != 0:
        raise RuntimeError("dump gagal:\n" + res.stdout + res.stderr)
    log(res.stdout.strip())
    return out


def load_dump(folder):
    with open(os.path.join(folder, "manifest.json"), encoding="utf-8") as f:
        man = json.load(f)
    buf = np.fromfile(os.path.join(folder, "buffer.bin"), dtype=np.uint8)
    man["_buf"] = buf
    man["_dir"] = folder
    return man


def _f32(man, off, n):
    return np.frombuffer(man["_buf"], dtype=np.float32, count=n, offset=off)


def _u32(man, off, n):
    return np.frombuffer(man["_buf"], dtype=np.uint32, count=n, offset=off)


def t2b(a):
    """Array (N, 3) koordinat Three -> Blender."""
    return np.stack([a[:, 0], -a[:, 2], a[:, 1]], axis=1)


def mat4_three(elements):
    """Matrix4 Three (kolom-mayor) -> mathutils.Matrix (ruang Three)."""
    e = elements
    return Matrix(((e[0], e[4], e[8], e[12]), (e[1], e[5], e[9], e[13]),
                   (e[2], e[6], e[10], e[14]), (e[3], e[7], e[11], e[15])))


def three_to_blender_matrix(m):
    return C @ m @ C_INV


# ---------------------------------------------------------------------------
# Warna
# ---------------------------------------------------------------------------
def srgb_to_linear(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_lin(h, alpha=1.0):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), alpha)


def snake(name):
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).lower()
    return re.sub(r"[^a-z0-9_]+", "_", s).strip("_")


# ---------------------------------------------------------------------------
# Tekstur
# ---------------------------------------------------------------------------
def image_pixels(img):
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    return px.reshape(h, w, 4)


def new_image(name, arr, non_color=False, alpha=True, fmt="PNG", quality=92):
    """Buat image Blender dari array (h, w, 3|4) float 0..1 lalu pack sebagai PNG/JPEG."""
    h, w = arr.shape[:2]
    if arr.shape[2] == 3:
        arr = np.concatenate([arr, np.ones((h, w, 1), np.float32)], axis=2)
    old = bpy.data.images.get(name)
    if old:
        bpy.data.images.remove(old)
    img = bpy.data.images.new(name, w, h, alpha=alpha, float_buffer=False)
    if non_color:
        img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(np.ascontiguousarray(arr, dtype=np.float32).ravel())
    ext = "png" if fmt == "PNG" else "jpg"
    tmp = os.path.join(tempfile.gettempdir(), "grafkom_img")
    os.makedirs(tmp, exist_ok=True)
    path = os.path.join(tmp, f"{name}.{ext}")
    sc = bpy.context.scene
    st = sc.render.image_settings
    st.file_format = "PNG" if fmt == "PNG" else "JPEG"
    st.color_mode = "RGBA" if (fmt == "PNG" and alpha) else "RGB"
    if fmt == "JPEG":
        st.quality = quality
    img.save_render(path, scene=sc)
    bpy.data.images.remove(img)
    img = bpy.data.images.load(path)
    img.name = name
    if non_color:
        img.colorspace_settings.name = "Non-Color"
    img.pack()
    return img


def normal_from_height(hgt, strength):
    """Normal map tangen (OpenGL, +Y atas) dari peta tinggi 0..1, tileable."""
    dx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * 0.5
    dy = (np.roll(hgt, 1, 0) - np.roll(hgt, -1, 0)) * 0.5  # baris 0 = bawah gambar Blender
    nx, ny = -dx * strength, -dy * strength
    nz = np.ones_like(hgt)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    n = np.stack([nx / ln, ny / ln, nz / ln], axis=2)
    return n * 0.5 + 0.5


# ---------------------------------------------------------------------------
# Nama grup dan material (bahasa Indonesia)
# ---------------------------------------------------------------------------
GROUP_LABELS = [
    # (nama grup Three, label)
    ("FloorAndPlinth", "lantai_plint"),
    ("StructuralColumns", "kolom"),
    ("MainHallStructure", "atap_gable"),
    ("OfficeRoom", "kantor"),
    ("CurvedStaircase", "tangga"),
    ("SteelWingStructure", "paviliun"),
    ("LampsAndFixtures", "lampu"),
    ("RoofTrim", "talang_lisplang"),
    ("SkylightDetails", "skylight"),
    ("Electrical", "listrik"),
    ("Signage", "papan_stiker"),
    ("OfficeDetails", "kantor_isi"),
    ("StairwellDetails", "tangga_detail"),
    ("WashCorner", "sudut_cuci"),
    ("SurfaceWear", "noda_keausan"),
    ("MezzanineDeck", "mezanin_dek"),
    ("SteelWingExtras", "paviliun_isi"),
    ("red-divider-wall", "dinding_merah"),
    ("office-interior-furniture", "kantor_mebel"),
    ("steel-picnic-tables", "meja_piknik"),
    ("wing-b-white-counter", "konter_putih"),
    ("WallFan", "kipas_dinding"),
    ("FireExtinguisher", "apar"),
]

BOOTHS = (("exsoe", -9.0, -5.3), ("waras", -5.3, -1.6), ("kedai", -1.6, 2.0))


def default_label(path, mesh):
    """Label grup dari jalur nama Three (dipakai untuk nama koleksi dan objek)."""
    x, _, z = mesh["center"]
    if "MezzanineAndNorthWall" in path:
        return "dinding_utara" if mesh["zone"] == "WA" else "mezanin"
    if "FoodStalls" in path or "StallClutter" in path:
        if z > -3.15:
            return "kedai_pelanggan"
        for bid, x0, x1 in BOOTHS:
            if x0 <= x < x1:
                return f"kedai_{bid}" if "FoodStalls" in path else f"isi_{bid}"
        return "kedai_umum"
    for key, label in GROUP_LABELS:
        if key in path:
            return label
    return "lain"


MAT_NAMES = {
    "floorTile": "keramik_lantai",
    "stairTile": "keramik_tangga",
    "concreteColumn": "beton_kolom",
    "concretePlinth": "beton_plint",
    "whitePlaster": "plester_putih",
    "orangeBeam": "balok_oranye",
    "redCounterWall": "dinding_merah",
    "woodSoffit": "plafon_kayu",
    "roofMetal": "atap_seng",
    "blackMullion": "rangka_hitam",
    "blueHandrail": "pegangan_biru",
    "clearGlass": "glass_bening",
    "frostedGlass": "glass_buram",
    "lampShade": "kap_lampu",
    "lampEmissive": "lampu_nyala",
    "darkWood": "kayu_gelap",
    "benchWood": "kayu_bangku",
    "lightWood": "kayu_lapis",
    "whiteTableTop": "laminasi_putih",
    "steelFrame": "rangka_baja",
    "picnicFrame": "rangka_piknik",
    "picnicTop": "baja_piknik",
    "stainlessSteel": "stainless",
    "cabinetWhite": "kabinet_putih",
    "rustyTray": "baki_karat",
    # kunci objek M di details.js / stallClutter.js
    "glassCup": "glass_gelas",
    "cupClear": "glass_cup",
    "jar": "glass_toples",
    "plasticBag": "kantong_plastik",
    "clearTin": "glass_kaleng",
    "gallon": "glass_galon",
    "bluePlastic": "glass_galon_biru",
    "trayMat": "glass_baki",
    # warna material tanpa nama di kode (dibuat langsung di argumen makeBox/Mesh)
    "#8a3b2b": "kayu_lapis_coklat",
    "#dc2626": "botol_saus_merah",
    "#facc15": "botol_saus_kuning",
    "#7f1d1d": "rice_cooker_merah",
    "#d97706": "jam_dinding_oranye",
    "#15803d": "tempat_gelas_hijau",
    "#0284c7": "termos_es_biru",
}

# ---------------------------------------------------------------------------
# Importer
# ---------------------------------------------------------------------------
class Importer:
    """Membuat material dan objek Blender dari dump untuk satu paket."""

    def __init__(self, man, prefix, labels=default_label, mat_names=None, textured=True, bump_gain=6.0,
                 overrides=None):
        """overrides: {nama_dasar_material: dict} untuk mengganti tekstur prosedural dengan
        tekstur foto (lihat _override_material)."""
        self.overrides = overrides or {}
        self.man = man
        self.prefix = prefix
        self.labels = labels                 # fungsi(path, mesh) -> label grup
        self.mat_names = mat_names or MAT_NAMES  # nama material Three -> nama Indonesia
        self.textured = textured
        self.bump_gain = bump_gain
        self.mats = {}                  # id dump -> bpy material
        self.images = {}
        self.objects = []
        self.root = bpy.data.collections.get(prefix) or bpy.data.collections.new(prefix)
        if self.root.name not in bpy.context.scene.collection.children:
            bpy.context.scene.collection.children.link(self.root)

    # -- material -------------------------------------------------------------
    def _image(self, tid, non_color=False):
        key = (tid, non_color)
        if key in self.images:
            return self.images[key]
        t = self.man["textures"][tid]
        img = bpy.data.images.load(os.path.join(self.man["_dir"], "tex", t["file"]))
        img.name = f"{self.prefix}_tex_{snake(t['name']) if t.get('name') else t['file'].split('.')[0]}"
        if non_color:
            img.colorspace_settings.name = "Non-Color"
        img.pack()
        self.images[key] = img
        return img

    def mat_base_name(self, m):
        if m["name"]:
            return self.mat_names.get(m["name"], snake(m["name"]))
        if m["hint"]:
            return self.mat_names.get(m["hint"], snake(m["hint"]))
        if m["map"] is not None:
            t = self.man["textures"][m["map"]]
            return snake(t["name"]) if t.get("name") else f"cetak_{t['file'].split('.')[0]}"
        return self.mat_names.get(m["color"].lower(), "warna_" + m["color"].lstrip("#"))

    def material(self, mid):
        if mid in self.mats:
            return self.mats[mid]
        m = self.man["materials"][mid]
        base = f"{self.prefix}_mat_{self.mat_base_name(m)}"
        name, k = base, 2
        while bpy.data.materials.get(name):
            name = f"{base}_{k}"
            k += 1
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        ov = self.overrides.get(self.mat_base_name(m)) if self.textured else None
        if ov:
            self._override_material(mat, m, ov)
            self.mats[mid] = mat
            return mat
        nt = mat.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        col = hex_lin(m["color"])
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = m["roughness"]
        bsdf.inputs["Metallic"].default_value = m["metalness"]
        mat.diffuse_color = hex_lin(m["color"], m["opacity"] if m["transparent"] else 1.0)
        mat.roughness = m["roughness"]
        mat.metallic = m["metalness"]
        mat.use_backface_culling = not m["doubleSided"]
        if not self.textured and m["map"] is not None and m["color"].lower() == "#ffffff":
            # blockout: warna rata-rata tekstur sebagai warna dasar
            px = image_pixels(self._image(m["map"]))
            avg = px[..., :3].reshape(-1, 3).mean(axis=0)
            col = (float(avg[0]), float(avg[1]), float(avg[2]), 1.0)
            bsdf.inputs["Base Color"].default_value = col
            mat.diffuse_color = (col[0], col[1], col[2], mat.diffuse_color[3])
        mat["three_name"] = m["name"] or m["hint"] or ""
        mat["env_map_intensity"] = m["envMapIntensity"]
        if m["decal"]:
            mat["decal"] = True

        if m["emissive"] and m["emissive"] != "#000000" and m["emissiveIntensity"] > 0:
            bsdf.inputs["Emission Color"].default_value = hex_lin(m["emissive"])
            bsdf.inputs["Emission Strength"].default_value = m["emissiveIntensity"]

        alpha_from_map = False
        if self.textured and m["map"] is not None:
            tex = self.man["textures"][m["map"]]
            img = self._image(m["map"])
            if tex["alpha"] and m["transparent"] and m["opacity"] < 0.999:
                img = self._alpha_scaled(m["map"], m["opacity"])
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = img
            tn.location = (-700, 300)
            white = m["color"].lower() == "#ffffff"
            if white:
                nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
            else:
                mix = nt.nodes.new("ShaderNodeMix")
                mix.data_type = "RGBA"
                mix.blend_type = "MULTIPLY"
                mix.inputs["Factor"].default_value = 1.0
                mix.location = (-350, 300)
                nt.links.new(tn.outputs["Color"], mix.inputs[6])
                mix.inputs[7].default_value = col
                nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
            if tex["alpha"]:
                alpha_from_map = True
                if m["alphaTest"] > 0:
                    rnd = nt.nodes.new("ShaderNodeMath")
                    rnd.operation = "ROUND"
                    rnd.location = (-350, 0)
                    nt.links.new(tn.outputs["Alpha"], rnd.inputs[0])
                    nt.links.new(rnd.outputs[0], bsdf.inputs["Alpha"])
                else:
                    nt.links.new(tn.outputs["Alpha"], bsdf.inputs["Alpha"])
            if m["emissiveMap"] is not None and m["emissiveMap"] == m["map"]:
                nt.links.new(tn.outputs["Color"], bsdf.inputs["Emission Color"])
                bsdf.inputs["Emission Strength"].default_value = max(m["emissiveIntensity"], 0.01)

        if self.textured and m["roughnessMap"] is not None:
            tr = nt.nodes.new("ShaderNodeTexImage")
            tr.image = self._image(m["roughnessMap"], non_color=True)
            tr.location = (-700, -50)
            self._rel_mapping(nt, tr, m["roughnessUV"], m)
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            sep.location = (-400, -50)
            nt.links.new(tr.outputs["Color"], sep.inputs[0])
            nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])

        if self.textured and m["bumpMap"] is not None and m["bumpScale"] > 0:
            img = self._normal_from_bump(m["bumpMap"], m["bumpScale"])
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = img
            tn.location = (-700, -350)
            self._rel_mapping(nt, tn, m["bumpUV"], m)
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.location = (-400, -350)
            nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

        if m["transparent"] or alpha_from_map:
            if not alpha_from_map:
                bsdf.inputs["Alpha"].default_value = m["opacity"]
            if m["alphaTest"] > 0:
                mat.surface_render_method = "DITHERED"
            else:
                mat.surface_render_method = "BLENDED"
        if mat.surface_render_method == "BLENDED" and "glass" not in mat.name                 and not bsdf.inputs["Alpha"].links:
            # transparan seluruhnya (bukan stiker ber-alpha tekstur): konvensi proyek
            # memberi kata "glass" agar didaftarkan ke aoHidden di Three
            gname, k = base.replace("_mat_", "_mat_glass_", 1), 2
            gbase = gname
            while bpy.data.materials.get(gname):
                gname = f"{gbase}_{k}"
                k += 1
            mat.name = gname
        self.mats[mid] = mat
        return mat

    def _override_material(self, mat, m, ov):
        """Material bertekstur foto menggantikan kanvas prosedural.

        ov: color, normal, roughness (path relatif root repo), dan metres (ukuran nyata satu
        tekstur, angka atau (u, v)) atau uv_scale (skala UV langsung). Opsional: metallic,
        normal_strength, env_map_intensity. Untuk UV metrik skala Mapping per sumbu =
        1 / (UV per meter * metres). Lihat bk_textures.py.
        """
        nt = mat.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        if "uv_scale" in ov:
            su, sv = ov["uv_scale"]
        else:
            mx, my = ov["metres"] if isinstance(ov["metres"], (tuple, list)) else (ov["metres"], ov["metres"])
            uvm = m.get("mapUV") or [1, 0, 0, 0, 1, 0, 0, 0, 1]
            su = 1.0 / (abs(uvm[0]) * mx)
            sv = 1.0 / (abs(uvm[4]) * my)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (-1150, 0)
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.vector_type = "POINT"
        mp.location = (-950, 0)
        mp.inputs["Scale"].default_value = (su, sv, 1.0)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

        def tex(key, y, non_color):
            img = bpy.data.images.load(os.path.join(REPO, ov[key]))
            img.name = f"{self.prefix}_foto_{os.path.basename(os.path.dirname(ov[key]))}_{key}"
            if non_color:
                img.colorspace_settings.name = "Non-Color"
            img.pack()
            n = nt.nodes.new("ShaderNodeTexImage")
            n.image = img
            n.location = (-700, y)
            nt.links.new(mp.outputs["Vector"], n.inputs["Vector"])
            return n

        nt.links.new(tex("color", 300, False).outputs["Color"], bsdf.inputs["Base Color"])
        # kekasaran_metalik.jpg sudah berformat glTF (G = roughness, B = metalik), jadi
        # exporter memakai JPEG ini apa adanya tanpa mengemas ulang ke PNG
        tr = tex("roughness", 0, True)
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.location = (-400, 0)
        nt.links.new(tr.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
        tn = tex("normal", -300, True)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.location = (-400, -300)
        nm.inputs["Strength"].default_value = ov.get("normal_strength", 1.0)
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        mat.use_backface_culling = not m["doubleSided"]
        mat.diffuse_color = (0.8, 0.8, 0.8, 1.0)
        mat["three_name"] = m["name"] or m["hint"] or ""
        mat["env_map_intensity"] = ov.get("env_map_intensity", m["envMapIntensity"])
        mat["tekstur_foto"] = ov["color"]

    def _rel_mapping(self, nt, tex_node, uvm, m):
        """UV mesh sudah memakai transform peta warna. Bila peta lain (bump/roughness)
        punya repeat berbeda (mis. rusuk seng 19 cm vs warna 3,8 m), tambahkan node
        Mapping relatif; glTF mengekspornya sebagai KHR_texture_transform."""
        base = m["mapUV"]
        if not uvm or not base or m["map"] is None:
            return
        A = np.array([[base[0], base[3], base[6]], [base[1], base[4], base[7]], [0, 0, 1]])
        B = np.array([[uvm[0], uvm[3], uvm[6]], [uvm[1], uvm[4], uvm[7]], [0, 0, 1]])
        R = B @ np.linalg.inv(A)
        if np.allclose(R, np.eye(3), atol=1e-6):
            return
        tc = nt.nodes.new("ShaderNodeTexCoord")
        tc.location = (tex_node.location.x - 450, tex_node.location.y)
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.vector_type = "POINT"
        mp.location = (tex_node.location.x - 250, tex_node.location.y)
        mp.inputs["Location"].default_value = (float(R[0, 2]), float(R[1, 2]), 0.0)
        mp.inputs["Scale"].default_value = (float(R[0, 0]), float(R[1, 1]), 1.0)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], tex_node.inputs["Vector"])

    def _alpha_scaled(self, tid, opacity):
        key = (tid, "alpha", round(opacity, 3))
        if key in self.images:
            return self.images[key]
        src = self._image(tid)
        px = image_pixels(src).copy()
        px[..., 3] *= opacity
        name = f"{src.name}_a{int(round(opacity * 100))}"
        img = new_image(name, px, alpha=True, fmt="PNG")
        self.images[key] = img
        return img

    def _normal_from_bump(self, tid, scale):
        key = (tid, "nrm", scale)
        if key in self.images:
            return self.images[key]
        src = self._image(tid, non_color=True)
        hgt = image_pixels(src)[..., 0].astype(np.float64)
        n = normal_from_height(hgt, scale * self.bump_gain)
        name = f"{self._image(tid, non_color=True).name}_nrm"
        img = new_image(name, n.astype(np.float32), non_color=True, alpha=False, fmt="PNG")
        self.images[key] = img
        return img

    # -- mesh -----------------------------------------------------------------
    def _uv_matrix(self, m):
        e = m["mapUV"] or m["bumpUV"] or m["roughnessUV"]
        if not e:
            return None
        return np.array([[e[0], e[3], e[6]], [e[1], e[4], e[7]]], dtype=np.float64)

    def collect(self, keep=lambda mesh: True):
        """Kelompokkan mesh dump per (label, material) atau per node dinamis."""
        static, dynamic = {}, {}
        for i, me in enumerate(self.man["meshes"]):
            if not keep(me):
                continue
            if me["dyn"] is not None:
                dynamic.setdefault(me["dyn"], []).append(i)
                continue
            label = self.labels(me["path"], me)
            for g in me["groups"]:
                static.setdefault((label, g["mat"]), []).append((i, g["start"], g["count"]))
        return static, dynamic

    def _arrays(self, parts, convert=True):
        """Gabungkan bagian mesh -> (verts, tris, loop_normals, loop_uvs, mat_ids)."""
        V, T, LN, LUV, MI, R = [], [], [], [], [], []
        base = 0
        for (i, start, count) in parts:
            me = self.man["meshes"][i]
            n = me["count"]
            pos = _f32(self.man, me["pos"], n * 3).reshape(n, 3).astype(np.float64)
            nrm = _f32(self.man, me["nrm"], n * 3).reshape(n, 3).astype(np.float64) if me["nrm"] is not None else None
            uv = _f32(self.man, me["uv"], n * 2).reshape(n, 2).astype(np.float64) if me["uv"] is not None else np.zeros((n, 2))
            idx = _u32(self.man, me["idx"], me["idxCount"]).astype(np.int64)
            gmat = next(g["mat"] for g in me["groups"] if g["start"] == start)
            tri = idx[start:start + count].reshape(-1, 3)
            if me["flip"]:
                tri = tri[:, ::-1]
            # buang segitiga degenerasi
            a, b, c = pos[tri[:, 0]], pos[tri[:, 1]], pos[tri[:, 2]]
            area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
            tri = tri[area > 1e-12]
            if len(tri) == 0:
                continue
            um = self._uv_matrix(self.man["materials"][gmat])
            luv = uv[tri.ravel()]
            if um is not None:
                luv = (np.c_[luv, np.ones(len(luv))] @ um.T)
            ln = nrm[tri.ravel()] if nrm is not None else None
            V.append(pos)
            T.append(tri + base)
            LN.append(ln if ln is not None else np.zeros((tri.size, 3)))
            LUV.append(luv)
            MI.append(np.full(len(tri), gmat))
            R.append((base, base + n))
            base += n
        if not V:
            return None
        V = np.concatenate(V)
        LN = np.concatenate(LN)
        if convert:
            V = t2b(V)
            LN = t2b(LN)
        return V, np.concatenate(T), LN, np.concatenate(LUV), np.concatenate(MI), R

    def make_mesh(self, name, arrays, weld=1e-5):
        """Mesh dari array gabungan. Verteks kembar (seam UV/normal) dilas per
        primitif asal saja, sehingga balok berbeda yang kebetulan bersentuhan
        tidak tersambung."""
        V, T, LN, LUV, MI, ranges = arrays
        mids = sorted(set(MI.tolist()))
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", V.astype(np.float32).ravel())
        nl = len(T) * 3
        me.loops.add(nl)
        me.loops.foreach_set("vertex_index", T.ravel().astype(np.int32))
        me.polygons.add(len(T))
        me.polygons.foreach_set("loop_start", np.arange(0, nl, 3, dtype=np.int32))
        me.polygons.foreach_set("loop_total", np.full(len(T), 3, dtype=np.int32))
        remap = {m: k for k, m in enumerate(mids)}
        me.polygons.foreach_set("material_index", np.array([remap[m] for m in MI.tolist()], dtype=np.int32))
        uvl = me.uv_layers.new(name="UVMap")
        uvl.data.foreach_set("uv", LUV.astype(np.float32).ravel())
        for m in mids:
            me.materials.append(self.material(m))
        me.update(calc_edges=True)
        me.validate(clean_customdata=False)
        # normal asli disimpan sebagai atribut sudut, lalu verteks kembar dilas
        attr = me.attributes.new("bk_n", "FLOAT_VECTOR", "CORNER")
        attr.data.foreach_set("vector", LN.astype(np.float32).ravel())
        if weld:
            bm = bmesh.new()
            bm.from_mesh(me)
            bm.verts.ensure_lookup_table()
            allv = bm.verts[:]
            for a, b in ranges:
                if b - a > 1:
                    bmesh.ops.remove_doubles(bm, verts=allv[a:b], dist=weld)
            bm.to_mesh(me)
            bm.free()
        n = np.empty(len(me.loops) * 3, dtype=np.float32)
        me.attributes["bk_n"].data.foreach_get("vector", n)
        me.attributes.remove(me.attributes["bk_n"])
        n = n.reshape(-1, 3)
        ln = np.linalg.norm(n, axis=1)
        if np.all(ln > 0.5):
            me.normals_split_custom_set((n / ln[:, None]).tolist())
        return me

    def link(self, ob, label):
        col_name = f"{self.prefix}_{label}"
        col = bpy.data.collections.get(col_name)
        if col is None:
            col = bpy.data.collections.new(col_name)
            self.root.children.link(col)
        col.objects.link(ob)
        self.objects.append(ob)
        return ob

    def build_static(self, static):
        """Satu objek per (label, material)."""
        for (label, mid), parts in sorted(static.items(), key=lambda kv: (kv[0][0], kv[0][1])):
            arr = self._arrays(parts)
            if arr is None:
                continue
            mat = self.material(mid)
            mname = mat.name[len(self.prefix) + 5:]
            name = f"{self.prefix}_{label}_{mname}"
            me = self.make_mesh(name, arr)
            ob = bpy.data.objects.new(name, me)
            self.link(ob, label)
            ob["bk_label"] = label

    def build_dynamic(self, dynamic, names):
        """Node dinamis: anchor (empty) -> node -> anak, dengan transform lokal asli."""
        objs = {}
        for d in self.man["dynamic"]:
            if d["zone"] != self.prefix:
                continue
            nm = names(d)
            parts = []
            for i in dynamic.get(d["id"], []):
                me = self.man["meshes"][i]
                for g in me["groups"]:
                    parts.append((i, g["start"], g["count"]))
            arr = self._arrays(parts) if parts else None
            mesh = self.make_mesh(nm, arr) if arr else None
            ob = bpy.data.objects.new(nm, mesh)
            label = "dinamis"
            if d["parent"] is None:
                anchor = bpy.data.objects.new(nm + "_anchor", None)
                anchor.empty_display_type = "ARROWS"
                anchor.empty_display_size = 0.25
                self.link(anchor, label)
                anchor.matrix_world = three_to_blender_matrix(mat4_three(d["anchor"]))
                ob.parent = anchor
            else:
                ob.parent = objs[d["parent"]]
            t = Matrix.Translation(Vector(d["position"]))
            q = d["quaternion"]
            r = Quaternion((q[3], q[0], q[1], q[2])).to_matrix().to_4x4()
            s = Matrix.Diagonal(Vector((*d["scale"], 1.0)))
            ob.matrix_parent_inverse = Matrix.Identity(4)
            ob.matrix_basis = three_to_blender_matrix(t @ r @ s)
            ob["three_rotation"] = d["rotation"]
            ob["dynamic"] = True
            self.link(ob, label)
            objs[d["id"]] = ob
        return objs


# ---------------------------------------------------------------------------
# Detail Blender
# ---------------------------------------------------------------------------
def add_bevel(ob, width=0.01, segments=2, angle_deg=40.0):
    """Bevel hidup (modifier) di tepi tajam; diterapkan otomatis saat ekspor .glb.
    Harden normals menjaga bidang besar tetap rata."""
    if ob.type != "MESH":
        return None
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.join_triangles(bm, faces=bm.faces, angle_face_threshold=math.radians(1.0),
                             angle_shape_threshold=math.radians(180), cmp_uvs=True)
    bm.to_mesh(ob.data)
    bm.free()
    mod = ob.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(angle_deg)
    mod.harden_normals = True
    mod.miter_outer = "MITER_ARC"
    mod.use_clamp_overlap = True
    return mod


def find_material(prefix, base):
    return bpy.data.materials.get(f"{prefix}_mat_{base}")


def detail_object(importer, builder, name, label, materials=None):
    """Ubah MeshBuilder (bk_mesh) menjadi objek detail di koleksi label."""
    mats = materials or {}
    for m in builder.mat_names:
        if m not in mats:
            mats[m] = bpy.data.materials[m]
    me = builder.to_mesh(mats)
    ob = bpy.data.objects.new(name, me)
    importer.link(ob, label)
    ob["bk_label"] = label
    ob["detail_blender"] = True
    return ob


# ---------------------------------------------------------------------------
# Scene, simpan, ekspor
# ---------------------------------------------------------------------------
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    sc.unit_settings.length_unit = "METERS"


def tri_count(obj):
    if obj.type != "MESH" or obj.data is None:
        return 0
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def tri_count_eval(obj):
    """Jumlah segitiga setelah modifier (bevel) diterapkan."""
    if obj.type != "MESH" or obj.data is None:
        return 0
    dg = bpy.context.evaluated_depsgraph_get()
    me = obj.evaluated_get(dg).to_mesh()
    n = sum(len(p.vertices) - 2 for p in me.polygons)
    obj.evaluated_get(dg).to_mesh_clear()
    return n


def save_blend(path):
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    log("tersimpan", path)


def export_glb(path, prefix, keep_separate=lambda ob: False):
    """Gandakan objek statis, gabungkan per material, ekspor bersama node dinamis.

    Objek di file .blend tetap terpisah per grup supaya mudah diedit; yang diekspor
    adalah salinan gabungan (satu mesh per material = satu draw call per material).
    """
    root = bpy.data.collections[prefix]
    export_col = bpy.data.collections.new(prefix + "_EKSPOR")
    bpy.context.scene.collection.children.link(export_col)
    by_mat = {}
    keep = []
    for ob in root.all_objects:
        if ob.get("dynamic") or ob.type != "MESH" or ob.parent is not None or keep_separate(ob):
            keep.append(ob)
            continue
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        me.transform(ob.matrix_world)
        for i, slot in enumerate(ob.material_slots):
            by_mat.setdefault(slot.material.name, []).append((me, i))
    return _export_with_normals(path, prefix, by_mat, keep, export_col)


def _export_with_normals(path, prefix, by_mat, keep, export_col):
    """Gabung per material dengan bpy.ops.object.join agar custom normal ikut terbawa."""
    created = []
    for mname, parts in sorted(by_mat.items()):
        obs = []
        for me, i in parts:
            m2 = me.copy()
            ob = bpy.data.objects.new("tmp", m2)
            export_col.objects.link(ob)
            # sisakan hanya wajah bermaterial i
            bm = bmesh.new()
            bm.from_mesh(m2)
            bm.faces.ensure_lookup_table()
            drop = [f for f in bm.faces if f.material_index != i]
            bmesh.ops.delete(bm, geom=drop, context="FACES")
            bm.to_mesh(m2)
            bm.free()
            if len(m2.polygons) == 0:
                bpy.data.objects.remove(ob)
                continue
            obs.append(ob)
        if not obs:
            continue
        bpy.ops.object.select_all(action="DESELECT")
        for ob in obs:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        if len(obs) > 1:
            bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        ob.name = mname.replace("_mat_", "_")
        ob.data.name = ob.name
        ob.data.materials.clear()
        ob.data.materials.append(bpy.data.materials[mname])
        for p in ob.data.polygons:
            p.material_index = 0
        created.append(ob)
    seen = {}
    for parts in by_mat.values():
        for me, _ in parts:
            seen[me.name] = me
    for me in seen.values():
        if me.users == 0:
            bpy.data.meshes.remove(me)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in created:
        ob.select_set(True)
    for ob in keep:
        ob.select_set(True)
        for ch in ob.children_recursive:
            ch.select_set(True)
        if ob.parent:
            ob.parent.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_extras=True,
        export_draco_mesh_compression_enable=False,
        export_animations=False,
    )
    tris = sum(tri_count(o) for o in created) + sum(tri_count(o) for o in keep)
    log(f"ekspor {path}: {len(created)} mesh gabungan, {len(keep)} node terpisah, {tris} segitiga")
    for ob in created:
        bpy.data.objects.remove(ob)
    bpy.data.collections.remove(export_col)
    return tris
