# Tekstur foto (CC0)

Semua tekstur di folder ini berasal dari ambientCG (https://ambientcg.com), pustaka tekstur foto berlisensi CC0 (domain publik). Tekstur ini boleh dipakai, diubah, dan disebarkan tanpa atribusi, tetapi sumbernya tetap dicatat di sini.

| Folder | Sumber ambientCG | Ukuran nyata | Dipakai untuk |
|---|---|---|---|
| `lantai_keramik_putih/` | Tiles002 (2K) | 2 x 2 m, 4 x 4 keramik 50 cm | `keramik_lantai` |
| `plester_putih/` | Plaster001 (1K) | 2 x 2 m | `plester_putih` (dinding) |
| `beton_plint/` | Concrete031 (1K) | 2 x 2 m | `beton_plint` |
| `beton_kolom/` | Concrete016 (1K) | sekali keliling kolom, tiga kali sepanjang tinggi | `beton_kolom` |
| `plafon_kayu/` | WoodFloor064 (1K) | 3 x 3 m, papan sekitar 13 cm | `plafon_kayu` |
| `atap_seng/` | Metal032 (1K) | 3,8 x 3,8 m | `atap_seng` (rusuk dari geometri) |

Halaman sumber: `https://ambientcg.com/view?id=<nama aset>`, misalnya https://ambientcg.com/view?id=Tiles002.

Nama berkas:

- `warna.jpg`: warna dasar (sRGB). Kecuali keramik, kecerahan rata-ratanya disesuaikan dengan tekstur prosedural lama supaya pencahayaan adegan tidak berubah; pola dan variasinya tetap dari foto.
- `normal_gl.jpg`: normal map konvensi OpenGL, sama dengan glTF.
- `kekasaran_metalik.jpg`: format glTF, kanal G = roughness dari foto, kanal B = metalik (0, kecuali atap seng 0,5).

Tabel pemasangan ada di `blender/scripts/common/bk_textures.py` dan dipakai oleh skrip build Wing A dan Wing B.
