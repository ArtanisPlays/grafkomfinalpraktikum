"""Pilah mesh prosedural paket kedai: mana yang tetap diimpor, mana yang dibuang.

Yang dibuang ada dua macam:
  - bagian yang dibangun ulang di Blender mengikuti foto survei (spanduk, konter, pintu,
    etalase, bangku, X-banner, poster);
  - benda karangan kode lama yang tidak ada di foto (freezer, penggorengan, tabung gas,
    kompor, rak dinding, renceng sachet, kartu menu gantung, bangku plastik di sisi pembeli).

Semua kotak dalam ruang Three (Y atas, Z selatan): ((x0, x1), (y0, y1), (z0, z1)).
"""

BANGUN_ULANG_TEX = {"ExSoeBanner", "WarasBanner", "KedaiMinumanBanner", "MosaicTile",
                    "xBannerTex", "beberesTex", "qrisTex"}
BUANG_TEX = {"menuCard", "sachetStrip"}

# (jalur, nama bahan atau None untuk semua bahan, kotak pusat mesh)
SEMUA = ((-99, 99), (-99, 99), (-99, 99))
ATURAN = (
    # --- stalls.js: dibangun ulang -------------------------------------------------
    ("FoodStalls", "blackCounterTop", SEMUA),
    ("FoodStalls", "woodDoor", SEMUA),
    ("FoodStalls", "blackMullion", SEMUA),                       # kusen pintu, rangka bangku
    ("FoodStalls", "lightWood", SEMUA),                          # kabinet atas dan papan ExSoe
    ("FoodStalls", "steelFrame", SEMUA),
    ("FoodStalls", "darkWood", SEMUA),                           # meja siap saji ExSoe
    ("FoodStalls", "panRed", SEMUA),                             # bangku kotak merah
    ("FoodStalls", "#7f1d1d", SEMUA),                            # rice cooker (pindah ke rak)
    ("FoodStalls", "stainlessSteel", SEMUA),                     # etalase dan bangku tunggu
    ("FoodStalls", "clearGlass", SEMUA),
    ("FoodStalls", "food", SEMUA),
    ("FoodStalls", "warmGlow", SEMUA),
    ("FoodStalls", "tray", ((-9.0, -1.7), (1.0, 1.5), (-3.8, -3.2))),   # rak etalase (bukan baki Kedai)
    # --- stallClutter.js: karangan yang tidak ada di foto --------------------------
    ("StallClutter", "stoolRed", SEMUA),
    ("StallClutter", "stoolBlue", SEMUA),
    ("StallClutter", "stoolGreen", SEMUA),
    ("StallClutter", None, ((-8.95, -8.15), (0.0, 1.0), (-6.45, -5.3))),    # freezer ExSoe
    ("StallClutter", None, ((-7.25, -5.35), (0.0, 1.2), (-6.45, -5.3))),    # penggorengan, gas, selang
    ("StallClutter", None, ((-7.35, -6.3), (0.9, 1.4), (-3.75, -3.2))),     # ayam di etalase lama
    ("StallClutter", "dark", ((-9.0, 2.0), (2.1, 2.3), (-3.4, -3.1))),      # tali kartu menu / jaring jeruk
    ("StallClutter", None, ((-5.2, -4.4), (0.0, 1.2), (-6.0, -4.5))),       # meja kompor WARAS
    ("StallClutter", None, ((-4.95, -4.15), (0.9, 1.3), (-3.65, -3.35))),   # lauk di etalase lama
    ("StallClutter", None, ((-3.25, -1.8), (1.35, 1.95), (-6.45, -6.1))),   # rak dinding WARAS
    ("StallClutter", None, ((0.0, 1.2), (1.45, 1.95), (-6.45, -6.1))),      # rak sirup Kedai
    ("StallClutter", "orange", SEMUA),                                      # jaring jeruk gantung
    ("StallClutter", "tex:calendar", ((-5.5, -5.2), (0, 3), (-7, 0))),      # kalender ExSoe
    ("StallClutter", "tex:calendar", ((1.8, 2.1), (0, 3), (-7, 0))),        # kalender Kedai
)


def _di_dalam(c, kotak):
    return all(lo <= v <= hi for v, (lo, hi) in zip(c, kotak))


def buat_saringan(man):
    """Kembalikan fungsi keep(mesh) untuk Importer.collect dan daftar hitungan buangan."""
    mats, texs = man["materials"], man["textures"]
    hitung = {}

    def nama(mid):
        """Nama bahan Three (atau petunjuk/warna) dan, bila bertekstur, "tex:<nama kanvas>"."""
        m = mats[mid]
        out = [m["name"] or m["hint"] or m["color"]]
        if m["map"] is not None:
            out.append("tex:" + (texs[m["map"]].get("name") or ""))
        return out

    def keep(me):
        if me["zone"] != "KD":
            return False
        names = [n for g in me["groups"] for n in nama(g["mat"])]
        for n in names:
            if n.startswith("tex:") and (n[4:] in BANGUN_ULANG_TEX or n[4:] in BUANG_TEX):
                hitung[n] = hitung.get(n, 0) + 1
                return False
        for jalur, bahan, kotak in ATURAN:
            if jalur not in me["path"]:
                continue
            if bahan is not None and bahan not in names:
                continue
            if _di_dalam(me["center"], kotak):
                key = f"{jalur}:{bahan or '*'}"
                hitung[key] = hitung.get(key, 0) + 1
                return False
        return True

    return keep, hitung
