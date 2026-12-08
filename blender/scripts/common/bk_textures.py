"""Tekstur foto CC0 yang menggantikan kanvas prosedural (dipakai paket WA dan WB).

Sumber dan lisensi tiap folder ada di blender/tekstur/README.md. Kunci = nama dasar
material (MAT_NAMES di bk_util.py). Isian:
    folder      blender/tekstur/<folder>/{warna,normal_gl,kekasaran_metalik}.jpg
                (kekasaran_metalik: kanal G = roughness, B = metalik, sesuai glTF)
    metres      ukuran nyata satu tekstur (angka atau (u, v)) untuk material ber-UV metrik
    uv_scale    skala UV langsung untuk material ber-UV 0..1 (mis. silinder kolom)
    metallic    nilai metalik (sudah dibakar ke kanal B kekasaran_metalik.jpg; dicatat di sini)
    env_map_intensity, normal_strength (opsional)
"""

PHOTO_TEXTURES = {
    "keramik_lantai": {
        "folder": "lantai_keramik_putih",
        "metres": 2.0,              # 4 x 4 keramik 50 cm, nat di kelipatan 0,5 m seperti aslinya
        "env_map_intensity": 0.55,
    },
    "plester_putih": {
        "folder": "plester_putih",
        "metres": 2.0,
        "normal_strength": 0.6,
    },
    "beton_plint": {
        "folder": "beton_plint",
        "metres": 2.0,
    },
    "beton_kolom": {
        "folder": "beton_kolom",
        "uv_scale": (1.0, 3.0),     # sekali keliling (1,4 sampai 1,6 m), tiga kali sepanjang tinggi kolom
    },
    "plafon_kayu": {
        "folder": "plafon_kayu",
        "metres": 3.0,              # papan selebar kira-kira 13 cm
        "normal_strength": 0.7,
    },
    "atap_seng": {
        "folder": "atap_seng",
        "metres": 3.8,              # sama dengan tekstur lama; rusuk 19 cm dari geometri (bk_detail)
        "metallic": 0.5,
    },
}


def overrides(repo_rel="blender/tekstur"):
    """Bentuk yang dipakai Importer(overrides=...)."""
    out = {}
    for key, spec in PHOTO_TEXTURES.items():
        d = f"{repo_rel}/{spec['folder']}"
        out[key] = dict(spec, color=f"{d}/warna.jpg", normal=f"{d}/normal_gl.jpg", roughness=f"{d}/kekasaran_metalik.jpg")
    return out
