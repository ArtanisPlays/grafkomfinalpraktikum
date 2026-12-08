# Skrip paket 1 (WA_, cangkang Wing A)

Isi `blender/wing-a.blend` dan `praktikum-threejs-06/public/models/wing-a.glb` dibangun ulang dari nol oleh skrip ini. Jangan mengedit `.blend` secara manual tanpa memindahkan perubahannya ke skrip, karena build berikutnya akan menimpanya.

## Alur

1. `common/dump_procedural.mjs` menjalankan builder Three asli (`building.js`, `details.js`, `furniture.js`, ...) di Node. Kanvas diganti dengan `@napi-rs/canvas`. Geometri, material, dan tekstur milik zona WA ditulis ke folder sementara.
2. `common/bk_util.py` (`Importer`) membangun ulang semuanya di Blender:
   - satu objek per (grup, material) di koleksi `WA_<grup>`;
   - material Principled dengan tekstur di-pack;
   - bump map diubah menjadi normal map, peta kekasaran dihubungkan ke Roughness, alpha untuk stiker dan noda;
   - peta dengan repeat berbeda memakai node Mapping (diekspor sebagai `KHR_texture_transform`).
3. `wa_detail.py` menambahkan detail yang dimodelkan langsung di Blender.
4. Saat ekspor, objek statis digabung per material (satu draw call per material). Node dinamis disimpan terpisah dengan transform lokal Three yang asli.

## Pembagian zona

Aturan zona ada di `zoneOf()` dalam `dump_procedural.mjs`. Integrasi Three memakai aturan yang sama untuk menyembunyikan mesh prosedural yang sudah digantikan .glb. WA berisi:

- atap gable aula beserta plafon kayu dan skylight;
- lantai dan kolom sisi barat;
- ruang kantor kaca beserta isi dan mebelnya;
- dinding utara Wing A dan dinding merah pembatas;
- lampu, talang, listrik, papan, dan noda di sisi barat (x < 11,6).

## Detail Blender (`wa_detail.py`)

| Detail | Keterangan |
|---|---|
| Bevel | Modifier hidup (lebar 4 sampai 15 mm, harden normals) pada plester, balok jingga, dinding merah, plint, laminasi, kayu, kabinet; diterapkan saat ekspor. Kolom dan lampu tidak di-bevel karena silindernya sudah halus |
| Seng gelombang | Lembaran bergelombang sungguhan (rusuk 19 cm, sama dengan tekstur asli) di tiga bidang atap; muka atas pelat lama dihapus agar tidak z-fighting |
| List plafon | 78 batang kayu di setiap sambungan panel plafon 1,25 m, termasuk potongan di sekitar lubang skylight |
| Pintu kaca | Patch fitting atas/bawah, floor spring, dan kunci lantai pada pintu ganda relung dan pintu kaca kantor |
| Pintu kayu timur kantor | Rozet dan gagang tuas stainless di kedua sisi |
| Sakelar | Sakelar dan stopkontak di dinding relung, serta panel empat sakelar lampu aula di dinding barat laut |
| Talang | Tutup ujung talang kotak selatan |

## Node dinamis

| Node | Animasi di Three |
|---|---|
| `WA_panel_plafon_lepas` | Panel plafon yang lepas dan berayun dari engselnya. `rotation.x = 0.2 + sin(t*0.9)*0.035 + sin(t*2.3+1)*0.012`, `rotation.z = 0.07 + sin(t*0.6+2)*0.012` |

## Perintah

Jalankan dari root repo dengan Blender 5.3 dan Node. Saat pertama kali dijalankan, `npm install` di `blender/scripts/common` dilakukan otomatis.

```bash
"D:/Blender/blender.exe" -b --factory-startup --python blender/scripts/wing-a/build_wing_a.py
"D:/Blender/blender.exe" -b blender/wing-a.blend --python blender/scripts/common/final_check.py
node blender/scripts/common/verify_glb.mjs praktikum-threejs-06/public/models/wing-a.glb <folder_dump> WA
"D:/Blender/blender.exe" -b blender/wing-a.blend --python blender/scripts/common/render_preview.py -- <folder_output> eevee overview,skylight,kantor 960
```

Opsi build: `--no-export` (hanya `.blend`), `--dump DIR` (pakai dump yang sudah ada).

## Hasil pemeriksaan akhir

- 104 objek mesh, 36.452 segitiga (batas 100.000), 77 material, 35 gambar (semua di-pack, maksimal 2048 px).
- Tepi non-manifold: 0.
- Ada 4 muka luas nol hasil modifier bevel; mesh dasarnya bersih.
- Bounding box .glb sama dengan geometri prosedural.
- Material kaca: `WA_mat_glass_bening`, `WA_mat_glass_buram`, `WA_mat_glass_galon`.

Konversi koordinat: Blender (X, Y, Z) = Three (x, -z, y).
