# Skrip paket 3 (KD_, kedai)

Isi `blender/kedai.blend` dan `praktikum-threejs-06/public/models/kedai.glb` dibangun ulang dari nol oleh skrip ini. Jangan mengedit `.blend` secara manual tanpa memindahkan perubahannya ke skrip, karena build berikutnya akan menimpanya.

Acuan bentuk adalah foto survei 11 November 2026 di `final project/06_food-stalls/` (tidak ikut repo).

## Alur

1. `buat_tekstur.py` (Python biasa) memotong dan meluruskan foto survei menjadi tekstur di `blender/tekstur/kedai/`. Cukup dijalankan ulang bila titik sudut atau fotonya berubah; hasilnya ikut repo.
2. `common/dump_procedural.mjs` menjalankan builder Three asli (`stalls.js`, `stallClutter.js`, `details.js`) di Node dan menulis geometri zona KD ke folder sementara.
3. `kd_pilah.py` memilah mesh prosedural: 277 dari 503 mesh dibuang, yaitu bagian yang dibangun ulang dan benda karangan yang tidak ada di foto.
4. `common/bk_util.py` (`Importer`) membangun sisanya di Blender: satu objek per (koleksi, material).
5. `kd_detail.py` memasang bagian yang dimodelkan di Blender, memakai bentuk dari `kd_bentuk.py` dan bahan dari `kd_bahan.py`.
6. Saat ekspor, objek statis digabung per material (satu draw call per material). Paket ini tidak punya node dinamis.

## Yang dimodelkan di Blender

| Bagian | Keterangan | Foto acuan |
|---|---|---|
| Spanduk booth | Papan lis putih selebar bay dan spanduk cetak 3,36 x 1,10 m bertekstur foto, bilah penjepit atas dan bawah. Tepi bawah turun dari 2,25 m ke 1,95 m supaya proporsi spanduk mendekati aslinya | `IMG20261111153923`, `IMG_20261111_154322` |
| Konter | Bidang mozaik (foto, ubin 3 cm, 26 baris) di antara tiang granit hitam, pita granit, daun meja dari ubin 40 cm dengan bevel di sambungan, kaki L berlapis granit | `IMG_20261111_154342` |
| Pintu belakang | Kusen gelap, daun pintu kayu berjendela sempit (foto) dengan gagang tuas stainless di WARAS dan Kedai. Di ExSoe bukaan ke dapur dipasang sebagai gambar datar | `IMG_20261111_154357`, `IMG_20261111_154342` |
| ExSoe | Etalase penghangat berkaca miring dengan lampu dan ayam goreng, bangku tunggu baja 3 dudukan, dua bangku plastik merah, rak kayu rendah dengan rice cooker | `IMG_20261111_154342` |
| WARAS | Etalase kaca berangka aluminium tiga tingkat, wadah plastik, tegakan QRIS, bangku tunggu hitam, kursi lipat berbantal oranye, tiga kertas di sekat timur, sapu | `IMG_20261111_154351` |
| Kedai Minuman | X-banner 60 x 160 cm, tiga poster halal di sekat barat, kemasan snack di baki, tegakan QRIS | `IMG_20261111_154322` |
| Unit kosong | Bay baru di barat ExSoe (x -12,86 sampai -9,06): sekat barat, kabinet atas kayu lapis dengan dua lampu TL lama, konter mozaik, papan kayu lapis penutup celah, meja gelap dan dua kursi | `IMG_20261111_154357` |
| Umum | Poster "BUDAYAKAN BEBERES" melengkung di kolom timur, noda dinding (stiker ber-alpha), sakelar, stopkontak, dan pipa PVC tempel | `IMG_20261111_154351` |

Posisi dipilih di tempat yang kosong. Setiap build mencatat tumpang tindih tiap objek detail dengan geometri prosedural yang tersisa (log `tabrakan ...`); angka pada `struktur` berasal dari konter dan papan lis yang menempel ke sekat.

## Yang dibuang dari geometri prosedural

Tidak ada di foto, sehingga tidak diimpor: freezer, penggorengan, dan tabung gas ExSoe; meja kompor dan rak dinding WARAS; rak sirup dan jaring jeruk Kedai; renceng sachet dan kartu menu gantung; enam bangku plastik di sisi pembeli; kabinet kayu di atas ExSoe (aslinya milik unit kosong di sebelahnya); papan `KHUSUS KARYAWAN` dan pelat tendang pintu.

Sudut cuci (`WashCorner`) tidak diubah. Wastafel, cermin, dan tumpukan bangkunya sekarang berada di dalam unit kosong; tempat sampah dan rak piring berada di depannya.

## Catatan untuk paket lain

- **Lebar bay.** Bay di `layoutSpec.js` selebar 3,7 m, sedangkan aslinya kira-kira 2,5 m (dua bay di antara dua kolom). Spanduk foto (rasio asli sekitar 2,6 : 1) karena itu direntangkan kira-kira 1,15 kali. Mengubah lebar bay berarti mengubah `layoutSpec.js`, jadi tidak dilakukan di paket ini.
- **Unit kosong** memakai dinding utara Wing A sebagai dinding belakang dan mengurung papan gabus (WA) serta APAR (WB) yang sudah ada di sana. Tidak ada objek paket lain yang dipindah.
- **Kolom tengah** (x = -3,5) sudah punya papan "beberes" dari paket Wing A, jadi poster foto hanya dipasang di kolom timur (x = 1,5), di bawah papan evakuasi.
- **`models.js` tidak perlu diubah.** Bahan `KD_mat_tube` dan `KD_mat_fridge_front` tetap ada dengan nama yang sama; lampu etalase memakai emisi tetap.

## Koleksi

| Koleksi | Isi |
|---|---|
| `KD_kedai_exsoe`, `KD_kedai_waras`, `KD_kedai_kedai` | Dinding sekat, spanduk, konter, pintu, instalasi listrik |
| `KD_isi_exsoe`, `KD_isi_waras`, `KD_isi_kedai` | Etalase, mebel, kertas, dan isi konter |
| `KD_kedai_kosong`, `KD_isi_kosong` | Unit kosong di barat ExSoe |
| `KD_kedai_pelanggan` | Benda prosedural di depan konter (z > -3,15) |
| `KD_kedai_umum` | Noda dinding dan poster kolom |
| `KD_sudut_cuci` | Wastafel, cermin, rak piring, dan perlengkapan sudut cuci |

## Perintah

Jalankan dari root repo dengan Blender 5.3 dan Node. Ganti jalur Blender sesuai komputer masing-masing.

```bash
python blender/scripts/kedai/buat_tekstur.py
"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup --python blender/scripts/kedai/build_kedai.py
"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/kedai.blend --python blender/scripts/common/final_check.py
node blender/scripts/common/verify_glb.mjs praktikum-threejs-06/public/models/kedai.glb <folder_dump> KD
```

Opsi build: `--no-export` (hanya `.blend`), `--dump DIR` (pakai dump yang sudah ada). `buat_tekstur.py` butuh Pillow dan numpy, serta folder `final project/`.

## Hasil pemeriksaan akhir

- 95 objek mesh dan 29.842 segitiga (batas 100.000); di `.glb` menjadi 97 mesh gabungan.
- 97 material dan 16 gambar; semua gambar di-pack dan tidak ada yang lebih dari 2048 px. Ukuran `.glb` 2,9 MB.
- Tidak ada tepi non-manifold maupun muka luas nol (`final_check.py`: LULUS).
- `verify_glb.mjs` melaporkan cakupan verteks prosedural sekitar 50 persen. Ini disengaja: separuh geometri lama dibuang atau dibangun ulang, dan bounding box melebar ke x = -12,86 karena unit kosong.
- Material kaca dan transparan memuat kata `glass` (termasuk `KD_mat_glass_etalase` dan `KD_mat_glass_wadah_plastik`) supaya bisa didaftarkan ke `aoHidden`. Noda dinding transparan lewat alpha tekstur dan bertanda `decal`.
- Dicoba di scene dengan kode `blender-integrasi`: keempat paket terpasang, 503 mesh prosedural KD dilepas, tidak ada galat di konsol, siang dan malam.

Konversi koordinat: Blender (X, Y, Z) = Three (x, -z, y).
