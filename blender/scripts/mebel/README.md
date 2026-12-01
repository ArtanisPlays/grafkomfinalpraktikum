# Skrip paket 4 (MP_, mebel dan properti)

Semua objek di `blender/mebel-properti.blend` dibangun ulang oleh skrip ini, jadi jangan mengedit `.blend` secara manual tanpa memindahkan perubahannya ke skrip.

| Skrip | Fungsi |
|---|---|
| `build_mebel.py` | Bangun ulang scene dari nol, cetak tabel posisi dan segitiga, simpan `.blend`, ekspor `.glb` |
| `verify_glb.py` | Baca `.glb` hasil ekspor, bandingkan posisi dan rotY setiap node dengan `layoutSpec.js` |
| `render_preview.py` | Tangkapan layar Workbench dan cek objek yang tembus lantai |
| `mp_util.py` | Konversi Three ke Blender, `MeshBuilder`, pembaca spec (lewat Node, cadangannya `layout_spec_cache.json`) |
| `mp_assets.py` | Geometri tiap aset (angka dari `furniture.js` dan `props.js`) |
| `mp_materials.py` | Material `MP_mat_*` |

Perintah (dari root repo):

```bash
"D:/Blender/blender.exe" -b --factory-startup --python blender/scripts/mebel/build_mebel.py
"D:/Blender/blender.exe" -b --factory-startup --python blender/scripts/mebel/verify_glb.py
"D:/Blender/blender.exe" -b blender/mebel-properti.blend --python blender/scripts/mebel/render_preview.py -- <folder_output> <prefix>
```

Konversi: Blender (X, Y, Z) = Three (x, -z, y). Rotasi Z Blender = rotY Three.
