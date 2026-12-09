"""Siapkan profil Blender terpisah berisi add-on MPFB (MakeHuman) dan paket aset CC0 untuk build_orang.py.

Profil Blender milikmu sendiri tidak diubah: semuanya dipasang di folder profil yang kamu tentukan.

    python blender/scripts/orang/siapkan_mpfb.py <folder profil> [path blender.exe]

Lalu jalankan build dengan profil itu:

    set BLENDER_USER_RESOURCES=<folder profil>
    blender -b --python blender/scripts/orang/build_orang.py

Lisensi: MPFB GPL-3.0 (hanya alat, tidak ikut ke hasil). Paket aset MakeHuman yang dipakai versi CC0.
"""
import hashlib
import os
import subprocess
import sys
import urllib.request
import zipfile

MPFB_URL = ("https://extensions.blender.org/download/sha256:"
            "c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/add-on-mpfb-v2.0.18.zip")
MPFB_SHA256 = "c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad"
PACKS = ["makehuman_system_assets", "shirts01", "pants01", "shoes01", "hair01", "skirts01"]
PACK_URL = "https://files.makehumancommunity.org/asset_packs/{0}/{0}_cc0.zip"
UA = {"User-Agent": "grafkom-asset-fetch"}


def download(url, path):
    if os.path.isfile(path):
        return path
    print("unduh", url)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req) as r, open(path + ".part", "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    os.replace(path + ".part", path)
    return path


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    prof = os.path.abspath(sys.argv[1])
    blender = sys.argv[2] if len(sys.argv) > 2 else "blender"
    dl = os.path.join(prof, "_unduhan")
    os.makedirs(dl, exist_ok=True)

    z = download(MPFB_URL, os.path.join(dl, "mpfb.zip"))
    if hashlib.sha256(open(z, "rb").read()).hexdigest() != MPFB_SHA256:
        raise SystemExit("sha256 MPFB tidak cocok")
    env = dict(os.environ, BLENDER_USER_RESOURCES=prof)
    subprocess.run([blender, "-b", "--factory-startup", "--command", "extension", "install-file",
                    "-r", "user_default", "-e", z], env=env, check=True)

    data = os.path.join(prof, "extensions", ".user", "user_default", "mpfb", "data")
    os.makedirs(data, exist_ok=True)
    for p in PACKS:
        zp = download(PACK_URL.format(p), os.path.join(dl, f"{p}_cc0.zip"))
        with zipfile.ZipFile(zp) as zf:
            bad = [n for n in zf.namelist() if n.startswith(("/", "\\")) or ".." in n.split("/")]
            if bad:
                raise SystemExit(f"isi zip mencurigakan di {p}: {bad[:3]}")
            zf.extractall(data)
        print("paket", p, "terpasang")
    print("selesai. set BLENDER_USER_RESOURCES=" + prof)


main()
