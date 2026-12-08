# Tekstur paket kedai

Semua file di folder ini dibuat oleh `blender/scripts/kedai/buat_tekstur.py` dari foto survei kelompok sendiri (11 November 2026, folder `final project/06_food-stalls/`, tidak ikut repo). Tidak ada tekstur dari pihak luar.

| File | Ukuran | Sumber | Dipakai untuk |
|---|---|---|---|
| `spanduk_exsoe.jpg` | 1536 x 512 | `IMG20261111153923.jpg` | Spanduk ExSoe |
| `spanduk_waras.jpg` | 1536 x 512 | `IMG20261111153923.jpg` | Spanduk WARAS |
| `spanduk_kedai.jpg` | 1536 x 512 | `IMG_20261111_154322.jpg` | Spanduk Kedai Minuman |
| `mozaik_konter.jpg` | 2048 x 522 | `IMG_20261111_154342.jpg` | Mozaik muka konter |
| `pintu_kayu.jpg` | 420 x 1028 | `IMG_20261111_154357.jpg` | Daun pintu belakang WARAS dan Kedai |
| `pintu_dapur.jpg` | 420 x 1028 | `IMG_20261111_154342.jpg` | Bukaan ke dapur di ExSoe |
| `kayu_lapis_kabinet.jpg` | 1024 x 420 | `IMG_20261111_154357.jpg` | Kabinet atas dan papan unit kosong |
| `xbanner_kedai.jpg` | 480 x 1280 | `IMG_20261111_154322.jpg` | X-banner Kedai Minuman |
| `poster_beberes.jpg` | 724 x 1024 | `IMG_20261111_154351.jpg` | Poster di kolom |
| `poster_halal_tiga.jpg` | 900 x 240 | `IMG_20261111_154322.jpg` | Tiga poster di sekat Kedai |
| `kertas_mohon_bantuan.jpg` | 512 x 362 | `IMG_20261111_154351.jpg` | Kertas himbauan WARAS |
| `kertas_qris.jpg` | 362 x 512 | `IMG_20261111_154351.jpg` | Kertas dan tegakan QRIS |
| `kertas_menu_waras.jpg` | 362 x 580 | `IMG_20261111_154351.jpg` | Daftar menu WARAS |
| `noda_dinding.png` | 256 x 256 | prosedural (numpy) | Noda dinding, ber-alpha |

`mozaik_konter.txt` berisi jumlah kolom, jumlah baris, dan ukuran satu ubin dalam meter; dibaca `kd_detail.py` untuk menghitung UV.

## Olahan

- **Pelurusan.** Setiap potongan diambil dari empat titik sudut di foto asli (4096 x 3072) dan diluruskan dengan transformasi perspektif. Titiknya tertulis di skrip.
- **Spanduk.** Kontras diregangkan sedikit; lampu yang menutupi tepi atas spanduk ExSoe ditambal; silau lampu di belakang spanduk Kedai diratakan.
- **Mozaik.** Jarak grid ubin diukur dengan autokorelasi, lalu potongan diskalakan dan dipotong tepat di garis nat. Potongan itu disandingkan dengan cerminannya, sehingga tekstur berulang tanpa garis sambungan. Satu noda saus merah ditimpa ubin di sebelahnya.
- **Pintu.** Stiker KELUAR dan stiker wifi ditimpa serat kayu di bawahnya.
- **X-banner.** Bagian bawah yang tertutup konter dan galon di foto diisi warna latar spanduk.
