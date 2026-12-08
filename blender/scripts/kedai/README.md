# Skrip paket 3 (KD_, kedai)

Isi `blender/kedai.blend` dan `praktikum-threejs-06/public/models/kedai.glb` dibangun ulang dari nol oleh skrip ini. Jangan mengedit `.blend` secara manual tanpa memindahkan perubahannya ke skrip, karena build berikutnya akan menimpanya.

## Alur

1. `common/dump_procedural.mjs` menjalankan builder Three asli (`stalls.js`, `stallClutter.js`, `details.js`) di Node. Geometri, material, dan tekstur kanvas zona KD (spanduk, menu, QRIS, label kemasan, ubin mozaik) ditulis ke folder sementara.
2. `common/bk_util.py` (`Importer`) membangun ulang semuanya di Blender: satu objek per (koleksi, material), material Principled dengan tekstur di-pack, bump map dijadikan normal map.
3. `kd_detail.py` menambahkan detail yang dimodelkan langsung di Blender.
4. Saat ekspor, objek statis digabung per material (satu draw call per material). Paket ini tidak punya node dinamis.

## Koleksi

| Koleksi | Isi |
|---|---|
| `KD_kedai_exsoe`, `KD_kedai_waras`, `KD_kedai_kedai` | Bangunan booth: spanduk, konter mozaik, daun meja granit, dinding sekat, pintu staf, perangkat tambahan |
| `KD_isi_exsoe`, `KD_isi_waras`, `KD_isi_kedai` | Isi booth: etalase, rice cooker, wajan, galon, toples, rak, kemasan |
| `KD_kedai_pelanggan` | Benda di depan konter (z > -3,15) |
| `KD_kedai_umum` | Benda di luar rentang booth |
| `KD_sudut_cuci` | Wastafel, cermin, sabun, ember, dan perlengkapan sudut cuci |

## Detail Blender (`kd_detail.py`)

| Detail | Keterangan |
|---|---|
| Perbaikan pintu staf | Di kode asli, muka depan daun pintu sebidang dengan kusen hitam di belakangnya, sehingga terjadi z-fighting dan pintu tampak hitam. Daun pintu dimajukan 2 mm sehingga kusen menjadi bingkai |
| Bevel | Modifier hidup pada daun meja granit, dinding booth, pintu kayu, dan kayu |
| Perangkat pintu staf | Rozet dan gagang tuas stainless, lubang kunci, pelat tendang (Waras dan Kedai; di Exsoe ada rak di depan kaki pintu), papan akrilik `KHUSUS KARYAWAN` dengan huruf timbul (font Arial Bold) |
| Instalasi listrik | Sakelar, stopkontak ganda, dan pipa PVC tempel ke plafon dengan tiga klem per booth |

Posisi perangkat dipilih di bidang dinding yang kosong. Setiap build memeriksanya dengan BVH (log `tabrakan ...: 0`).

## Perintah

Jalankan dari root repo dengan Blender 5.3 dan Node.

```bash
"D:/Blender/blender.exe" -b --factory-startup --python blender/scripts/kedai/build_kedai.py
"D:/Blender/blender.exe" -b blender/kedai.blend --python blender/scripts/common/final_check.py
node blender/scripts/common/verify_glb.mjs praktikum-threejs-06/public/models/kedai.glb <folder_dump> KD
"D:/Blender/blender.exe" -b blender/kedai.blend --python blender/scripts/common/render_preview.py -- <folder_output> eevee kedai,pintu_staf 960
```

Opsi build: `--no-export` (hanya `.blend`), `--dump DIR` (pakai dump yang sudah ada).

## Hasil pemeriksaan akhir

- 158 objek mesh dan 38.040 segitiga (batas 100.000).
- 104 material dan 17 gambar; semua gambar di-pack dan tidak ada yang lebih dari 2048 px.
- Tidak ada tepi non-manifold maupun muka luas nol.
- Bounding box .glb sama dengan geometri prosedural.
- Material kaca dan transparan, termasuk `KD_mat_glass_kantong_plastik` dan `KD_mat_glass_tray`, memuat kata `glass` supaya bisa didaftarkan ke `aoHidden`.

Konversi koordinat: Blender (X, Y, Z) = Three (x, -z, y).
