# Skrip paket 4 (MP_, mebel dan properti)

Seluruh isi `blender/mebel-properti.blend` dan `praktikum-threejs-06/public/models/mebel-properti.glb` dibangun ulang dari nol oleh skrip ini. Jangan mengedit `.blend` secara manual tanpa memindahkan perubahannya ke skrip, karena build berikutnya akan menimpanya.

| Skrip | Fungsi |
|---|---|
| `build_mebel.py` | Bangun ulang scene, cetak tabel posisi dan segitiga, simpan `.blend`, ekspor `.glb` |
| `verify_glb.py` | Baca `.glb`, bandingkan posisi/rotY tiap node dengan `layoutSpec.js`, cek linked duplicate dan alpha mode |
| `final_check.py` | Non-manifold, tepi terbuka, normal terbalik, skala, bounding box vs spec, daftar tekstur |
| `render_preview.py` | Tangkapan layar (Workbench atau EEVEE) per kelompok, cek objek tembus lantai |
| `mp_util.py` | Konversi Three ke Blender, `MeshBuilder` (box ber-bevel, panel, lathe, grid, harden normals, weld per primitif), pembaca spec lewat Node (cadangan `layout_spec_cache.json`) |
| `mp_assets.py` | Geometri meja, printing station, papan, alarm, lemari, tanaman, aksesori |
| `mp_cat.py` | Kucing: metaball, remesh, Subdivision Surface, Decimate, atlas bulu hasil rasterisasi, mata, kumis |
| `mp_materials.py` | Material `MP_mat_*` dan sambungan teksturnya |
| `mp_textures.py` | Tekstur prosedural numpy (kayu, laminasi, cat baja, kabinet, kayu lapis, daun) |
| `mp_signs.py` | Tekstur tulisan dirender di Blender (papan, layar, panel, keyboard, label). Foto asli di `blender/referensi/` otomatis dipakai bila ada (lihat `PHOTO_OVERRIDES`) |

Perintah (dari root repo, Blender 5.3):

```bash
"D:/Blender/blender.exe" -b --factory-startup --python blender/scripts/mebel/build_mebel.py
"D:/Blender/blender.exe" -b --factory-startup --python blender/scripts/mebel/verify_glb.py
"D:/Blender/blender.exe" -b blender/mebel-properti.blend --python blender/scripts/mebel/final_check.py
"D:/Blender/blender.exe" -b blender/mebel-properti.blend --python blender/scripts/mebel/render_preview.py -- <folder_output> <prefix> <blockout|meja|printing|tanaman|kucing|semua> <workbench|eevee>
```

Konversi: Blender (X, Y, Z) = Three (x, -z, y). Rotasi Z Blender = rotY Three. Skala semua objek 1; rotasi penempatan sengaja tidak di-apply agar mesh linked tetap dipakai bersama.

Kepala kucing (`MP_kucing_kepala`) adalah anak `MP_kucing` dengan pivot di leher dan rotasi lokal nol, siap dianimasikan dari kode.
