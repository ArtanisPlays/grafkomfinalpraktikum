# Skrip paket 2 (WB_, Wing B, tangga, dan mezanin)

Isi `blender/wing-b.blend` dan `praktikum-threejs-06/public/models/wing-b.glb` dibangun ulang dari nol oleh skrip ini. Jangan mengedit `.blend` secara manual tanpa memindahkan perubahannya ke skrip, karena build berikutnya akan menimpanya.

## Alur

1. `common/dump_procedural.mjs` menjalankan builder Three asli (`building.js`, `details.js`, `furniture.js`, `props.js`, ...) di Node, lalu menulis geometri, material, dan tekstur kanvas milik zona WB ke folder sementara.
2. `common/bk_util.py` (`Importer`) membangun ulang semuanya di Blender: satu objek per (grup, material) di koleksi `WB_<grup>`, material Principled dengan tekstur di-pack, bump map dijadikan normal map.
3. `wb_detail.py` menambahkan detail yang dimodelkan langsung di Blender.
4. Saat ekspor, objek statis digabung per material (satu draw call per material). Node dinamis disimpan terpisah dengan transform lokal Three yang asli.

## Pembagian zona

Aturan zona ada di `zoneOf()` dalam `dump_procedural.mjs`. Integrasi Three memakai aturan yang sama untuk menyembunyikan mesh prosedural yang sudah digantikan .glb. WB berisi:

- paviliun baja (atap, clerestory, kisi kaca gable) dan isinya;
- tangga lengkung dan detailnya;
- dek mezanin dan sisi mezanin di luar dinding utara Wing A;
- lantai, kolom, lampu, talang, listrik, dan papan di sisi timur (x ≥ 11,5 atau 11,6);
- meja piknik baja, konter putih, kipas dinding, dan APAR.

## Detail Blender (`wb_detail.py`)

| Detail | Keterangan |
|---|---|
| Bevel | Modifier hidup (lebar 4 sampai 15 mm, harden normals) pada plester, balok jingga, plint, keramik tangga, kayu, laminasi; diterapkan saat ekspor |
| Seng gelombang | Lembaran bergelombang sungguhan (rusuk 19 cm, tinggi 18 mm) di tiga bidang atap paviliun. Bidang barat utara yang terpuntir mengikuti permukaan bilinear `getSteelWingRoofY`. Bidang barat berhenti 0,3 m sebelum bubungan supaya tidak menembus tutup bubungan. Muka atas pelat seng lama dihapus |
| Pintu gudang bawah tangga | Rozet dan gagang tuas stainless, lubang kunci, dua engsel |
| Dinding gudang | Dua sakelar dan satu stopkontak |
| Pegangan tangga | Tutup ujung bulat di keenam ujung rel miring |

## Node dinamis

| Node | Animasi di Three |
|---|---|
| `WB_kipas_1_kepala`, `WB_kipas_2_kepala` | Kepala kipas berayun: `rotation.y = sin(t*0.55 + fase) * 0.62`, `rotation.x = 0.22` |
| `WB_kipas_1_baling`, `WB_kipas_2_baling` | Baling-baling berputar: `rotation.z = -t*21` |

Baling-baling adalah anak dari kepala, sehingga ikut berayun.

## Perintah

Jalankan dari root repo dengan Blender 5.3 dan Node. Saat pertama kali dijalankan, `npm install` di `blender/scripts/common` dilakukan otomatis.

```bash
"D:/Blender/blender.exe" -b --factory-startup --python blender/scripts/wing-b/build_wing_b.py
"D:/Blender/blender.exe" -b blender/wing-b.blend --python blender/scripts/common/final_check.py
node blender/scripts/common/verify_glb.mjs praktikum-threejs-06/public/models/wing-b.glb <folder_dump> WB
"D:/Blender/blender.exe" -b blender/wing-b.blend --python blender/scripts/common/render_preview.py -- <folder_output> eevee tangga,paviliun,atap_dekat,gudang 960
```

Opsi build: `--no-export` (hanya `.blend`), `--dump DIR` (pakai dump yang sudah ada).

## Hasil pemeriksaan akhir

- 102 objek mesh, 44.096 segitiga (batas 100.000), 79 material, 28 gambar (semua di-pack, maksimal 2048 px).
- Tepi non-manifold: 0.
- Ada 48 muka luas nol hasil modifier bevel; mesh dasarnya bersih.
- Bounding box .glb sama dengan geometri prosedural (selisihnya hanya beberapa milimeter karena bevel).
- Material kaca: `WB_mat_glass_bening`, `WB_mat_glass_galon`, `WB_mat_glass_gelas`.

Konversi koordinat: Blender (X, Y, Z) = Three (x, -z, y).
