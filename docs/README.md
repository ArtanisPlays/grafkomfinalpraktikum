# Panduan Kerja Blender: Kantin dan Hall Komunal Asrama ITS

Dokumen ini menjelaskan cara empat anggota kelompok membangun bagian utama kantin di Blender dan memasangkannya ke scene Three.js. Letakkan file ini di `blender/README.md`.

## 1. Cakupan

Yang dipindah ke Blender:

- Bangunan utama: Wing A (hall lesehan), Wing B (paviliun baja), mezanin, tangga, kantor asrama.
- Kedai makanan beserta isinya.
- Mebel dan properti di dalam bangunan.

Orang memakai paket tambahan `orang.glb` (lihat bagian 8, Orang). Yang tetap berupa kode prosedural: area luar, gedung sekitar, burung, langit dan waktu, refleksi lantai, dan post-processing.

## 2. Pembagian Paket

Perkiraan beban dihitung dari jumlah baris kode prosedural yang digantikan, jadi hanya sebagai pedoman kasar.

| Paket | Penanggung jawab | Isi | Prefix objek | Beban |
|---|---|---|---|---|
| 1. Cangkang Wing A | Faras | Lantai dan plinth, kolom, atap asimetris dan rangka skylight, jendela gable barat, balok jingga selatan, dinding pembatas merah, lampu gantung, kantor kaca asrama beserta interiornya | `WA_` | sekitar 1.000 baris |
| 2. Wing B, tangga, mezanin | Sandy | Paviliun baja, tangga putar putih, mezanin dan balkon, ruang bawah tangga, meja piknik baja, kipas dinding, APAR | `WB_` | sekitar 1.000 baris |
| 3. Kedai | Rendy | Kedai ExSoe, WARAS, dan Kedai Minuman, etalase, konter, galon, serta seluruh isi kedai (kulkas, peralatan masak, sachet gantung) | `KD_` | sekitar 1.200 baris |
| 4. Mebel, properti, integrasi | Dimas (Dice) | Meja lesehan, meja kantin, printing station, tanaman, kucing, papan PERHATIAN, serta kode integrasi (`GLTFLoader`, material, lampu, optimasi, walk mode) | `MP_` | sekitar 900 baris modeling ditambah integrasi |

Paket boleh ditukar antaranggota sesuai kemampuan (Blender atau kode), selama struktur paketnya tetap.

## 3. Struktur Folder

```text
blender/
  README.md              # dokumen ini
  wing-a.blend           # paket 1
  wing-b.blend           # paket 2
  kedai.blend            # paket 3
  mebel-properti.blend   # paket 4
  referensi/             # foto referensi per zona
praktikum-threejs-06/
  public/models/
    wing-a.glb
    wing-b.glb
    kedai.glb
    mebel-properti.glb
```

Satu file `.blend` untuk satu orang. Jangan mengedit `.blend` milik orang lain karena file binernya tidak bisa digabung (merge) oleh Git. Tambahkan `*.blend1` ke `.gitignore`.

## 4. Aturan Koordinat dan Skala

Semua orang memakai origin dunia yang sama. Jangan menggeser objek ke origin sendiri.

| Hal | Aturan |
|---|---|
| Satuan | Metric, Unit Scale 1.0, satu unit sama dengan satu meter |
| Sumbu di Blender | X timur, Y utara, Z atas |
| Lantai | Permukaan atas lantai interior berada di Z = 0 |
| Hasil di Three.js | Otomatis cocok dengan `LAYOUT_SPEC`: Y atas, sumbu Z negatif mengarah ke utara |
| Sebelum ekspor | Apply Scale dan Rotation (Ctrl+A) pada semua objek |

Ukuran dan posisi acuan ada di `praktikum-threejs-06/src/scene/layoutSpec.js`. Salin angkanya dari sana, jangan mengira-ngira.

## 5. Pengaturan Ekspor

Menu: File, Export, glTF 2.0 (.glb/.gltf).

| Bagian | Nilai |
|---|---|
| Format | glTF Binary (.glb) |
| Include | Pilih "Selected Objects" bila hanya mengekspor zona sendiri |
| Transform | +Y Up |
| Geometry | Apply Modifiers, UVs, dan Normals dicentang |
| Material | Export |
| Compression | Tidak dipakai (loader belum memuat Draco) |

## 6. Aturan Model

- **Budget segitiga.** Scene sekarang sekitar 413 ribu segitiga untuk satu pass render. Bagian Blender sebaiknya tidak melebihi itu, jadi sekitar 100 ribu segitiga per orang.
- **Gabungkan per material.** Sebelum ekspor, gabungkan objek yang materialnya sama (Ctrl+J) supaya draw call kecil. Saat ini scene memakai sekitar 132 batch.
- **Objek berulang** (kursi, bangku, botol) dibuat sebagai satu model kecil dan diperbanyak di kode dengan `InstancedMesh`, bukan digandakan ribuan kali di Blender.
- **Material sederhana.** Pakai Principled BSDF dengan base color, roughness, dan metallic. Tekstur maksimal 2048 piksel, format JPG atau PNG.
- **Kaca** diberi nama material `glass` agar bisa didaftarkan ke pass ambient occlusion (`aoHidden`).
- **Realisme.** Pakai foto referensi sebagai tekstur untuk papan, banner, dan menu. Tambahkan ketidaksempurnaan kecil (bevel, noda, keausan) agar tidak tampak terlalu bersih.
- **Penamaan.** Objek dan material memakai prefix paket, misalnya `WA_kolom_01`, `KD_etalase_exsoe`.

## 7. Alur Git

Setiap orang bekerja di branch masing-masing, lalu hasilnya digabung ke `main` lewat pull request.

| Orang | Branch |
|---|---|
| Faras | `blender-wing-a` |
| Sandy | `blender-wing-b` |
| Rendy | `blender-kedai` |
| Dimas | `blender-mebel` (kode integrasi di `blender-integrasi`) |

### Alur kerja

1. **Kode integrasi masuk lebih dulu.** Dimas membuat `src/scene/models.js` dan flag `USE_BLENDER` di branch `blender-integrasi`, lalu menggabungkannya ke `main` paling awal. Setelah itu semua orang mengambil `main` yang terbaru supaya bisa mencoba model masing-masing.
2. **Kerjakan di branch sendiri.** Buat branch dari `main`:
   ```bash
   git checkout main
   git pull
   git checkout -b blender-wing-a
   ```
3. **Modeling di Blender**, lalu ekspor `.glb` ke `praktikum-threejs-06/public/models/` dengan nama zona sendiri.
4. **Coba di scene.** Jalankan `npm run dev`, nyalakan flag zona sendiri di `USE_BLENDER`, dan periksa posisinya.
5. **Commit hanya file milik sendiri:** `.blend`, `.glb` zonanya, dan foto referensi. Jangan menyentuh file bersama (`layoutSpec.js`, `main.js`, `models.js`, `zones.js`). Bila ada yang perlu diubah di sana, minta Dimas.
   ```bash
   git add blender/wing-a.blend praktikum-threejs-06/public/models/wing-a.glb
   git commit -m "Tambah blockout Wing A"
   git push -u origin blender-wing-a
   ```
6. **Buka pull request ke `main`.** Tinjauan silang: Faras meninjau Sandy, Sandy meninjau Rendy, Rendy meninjau Dimas, Dimas meninjau Faras.
7. **Merge setelah disetujui**, lalu semua orang mengambil `main` terbaru sebelum melanjutkan tahap berikutnya.

Karena tiap orang hanya menyentuh file miliknya sendiri, hampir tidak akan ada konflik merge.

### Catatan

- Semua anggota perlu akses tulis (collaborator) ke repo. Bila ada yang belum, kerjakan lewat fork lalu buka pull request ke repo utama.
- GitHub menolak file di atas 100 MB. Jaga ukuran `.glb` dan `.blend` tetap kecil (tekstur maksimal 2048 piksel). Bila `.blend` membesar, pakai Git LFS.
- Commit boleh sering, tetapi pull request cukup per tahap (blockout, detail, final).

## 8. Integrasi ke Three.js

Integrasi ada di `src/scene/models.js` dan `src/scene/zones.js`, dan dipanggil dari `boot()` di `main.js`.

**Alur saat aplikasi dibuka:**

1. Keempat `.glb` (`wing-a`, `wing-b`, `kedai`, `mebel-properti`) mulai dimuat paralel saat boot dimulai, sementara tekstur dan geometri prosedural dibangun.
2. Setelah builder prosedural selesai, setiap mesh prosedural diberi zona dengan `zoneOf()` dari `zones.js`. Aturan ini sama persis dengan yang dipakai `blender/scripts/common/dump_procedural.mjs` saat model dibuat.
3. Mesh milik paket yang `.glb`-nya berhasil dimuat dilepas dari scene. Jumlah yang dilepas sama dengan jumlah mesh di dump: WA 793, WB 806, KD 503, MP 384.
4. Properti yang tidak dibawa glTF dipulihkan dari `extras` material:
   - `envMapIntensity`;
   - `polygonOffset` dan `renderOrder` untuk stiker, noda, dan lakban;
   - bayangan (benda transparan dan stiker tidak menghasilkan bayangan);
   - anisotropi tekstur.
5. Material bercahaya didaftarkan ke siklus siang-malam dengan nilai yang sama seperti aslinya (tabel `NIGHT_GLOWS`).
6. `mergeStaticMeshes()` lalu menggabungkan model `.glb` bersama sisa geometri prosedural, sehingga jumlah draw call tetap rendah.

**Animasi:**

| Node `.glb` | Penggerak |
|---|---|
| `WA_panel_plafon_lepas` | Menyalin rotasi `SkylightHangingPanel` prosedural, yang tetap dianimasikan oleh `details.js` |
| `WB_kipas_N_kepala`, `WB_kipas_N_baling` | Menyalin rotasi kepala dan rotor `WallFan_N` dari `props.js` |
| `MP_kucing`, `MP_kucing_kepala` | Napas dan gerakan menoleh dengan rumus `buildCat()` |

**Pembanding dan fallback:**

- `?model=prosedural`: tanpa `.glb` sama sekali.
- `?tanpa=WA,KD`: paket tertentu tetap prosedural.
- Bila sebuah `.glb` gagal dimuat, paket tersebut otomatis kembali ke versi prosedural, dengan peringatan di konsol.
- `window.__SCENE_DEBUG__.blenderStats` berisi paket yang terpasang, jumlah mesh yang dilepas, dan jumlah node yang dianimasikan.
- `?orang=prosedural`: orang tetap figur prosedural.

**Orang (`orang.glb`, `src/scene/peopleModel.js`):**

- Dibangun dari MakeHuman lewat add-on MPFB dengan aset CC0: `blender/scripts/orang/siapkan_mpfb.py` menyiapkan profil Blender terpisah, lalu `build_orang.py` membuat 8 varian (pria, wanita berhijab dengan rok atau celana, penjual bercelemek) dengan rig `game_engine`.
- `people.js` tetap membangun dan memose figur prosedural. `peopleModel.js` memilih varian, mewarnai baju, celana, rok, hijab, dan celemek dengan warna figur asli, lalu mengarahkan tulang rig mengikuti arah lengan, kaki, punggung, dan kepala figur.
- Orang yang diam dihitung skinning-nya sekali di CPU dan ikut digabung `mergeStaticMeshes`. Tiga pejalan kaki tetap `SkinnedMesh` yang diarahkan ulang setiap frame.

**Pohon (`pohon.glb`, `src/scene/pohonModel.js`):**

- `blender/scripts/pohon/build_pohon.py` mengunduh `tree_small_02` (Poly Haven, CC0, 2 juta segitiga) dan merampingkannya: setiap daun yang disimpan menjadi satu kartu bertekstur alfa, batang di-decimate. Ada dua tingkat detail, `PH_pohon` (sekitar 20 ribu segitiga) dan `PH_pohon_jauh` (sekitar 5 ribu).
- Pohon kanopi prosedural di `outdoor.js` diganti `THREE.LOD` setinggi pohon aslinya, berpindah ke versi jauh di atas 28 m. Daun tetap bergoyang dengan shader angin `wind.js`.
- `?pohon=prosedural`: pohon tetap prosedural.

**Langit (`public/textures/langit_siang.jpg`):**

- `blender/scripts/langit/build_langit.py` mengubah HDRI `kloofendal_48d_partly_cloudy_puresky` (Poly Haven, CC0) menjadi JPEG belahan atas langit, dengan matahari dihapus.
- Shader langit di `atmosphere.js` mencampur foto ini pada siang hari. Matahari, senja, dan malam tetap prosedural, jadi pengatur jam tetap berfungsi. Pantulan (IBL) ikut memakai foto karena di-bake dari shader yang sama.
- `?langit=prosedural`: langit prosedural saja.

**Catatan:**

- **Mengubah pembagian zona.** Ubah `zoneOf()` di `zones.js`, lalu bangun ulang paket yang terdampak dengan skrip di `blender/scripts/<paket>/`.
- **Walk mode.** Tinggi lantai memakai fungsi dari `layoutSpec.js`. Bila ada ukuran lantai yang berubah di Blender, perbarui juga spesifikasinya.
- **Lampu.** Titik lampu (PointLight) tetap diatur dari kode. Model hanya membawa geometri dan material.

## 9. Tahapan

| Tahap | Isi | Tenggat |
|---|---|---|
| 1. Blockout | Bentuk kasar dengan ukuran dan posisi yang benar, sudah bisa dimuat di scene | [isi tanggal] |
| 2. Detail dan material | Model lengkap, UV, material, dan tekstur | [isi tanggal] |
| 3. Final dan integrasi | Ekspor akhir, terpasang di scene, flag prosedural dimatikan | [isi tanggal] |

## 10. Checklist per Paket

- [ ] Blockout sudah dimuat di scene dan posisinya cocok dengan `layoutSpec.js`
- [ ] Model detail selesai dan sesuai foto referensi
- [ ] UV dan material selesai, tekstur maksimal 2048 piksel
- [ ] Objek digabung per material, jumlah segitiga sesuai budget
- [ ] Ekspor `.glb` ke `public/models/` dan terpasang di scene
- [ ] Tidak ada z-fighting, celah, atau objek menembus zona lain
- [ ] Sudah ditinjau satu anggota lain
- [ ] Screenshot untuk laporan sudah diambil
