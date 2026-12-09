"""Foto langit siang untuk shader langit (atmosphere.js), dari HDRI CC0 Poly Haven.

HDRI equirectangular diunduh (2k), lalu:
  - hanya belahan atas (cakrawala sampai zenit) yang disimpan;
  - matahari dihapus dan diisi dari sekitarnya, karena matahari, bayangan, dan halo tetap
    digerakkan oleh jam di atmosphere.js;
  - kecerahan dipetakan ke 8 bit (sRGB) dan disimpan sebagai JPEG kecil.

Jalankan dari root repo:

    blender -b --factory-startup --python blender/scripts/langit/build_langit.py

Hasil: praktikum-threejs-06/public/textures/langit_siang.jpg (baris atas = zenit, bawah = cakrawala)
"""
import json
import os
import tempfile
import urllib.request

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(REPO, "praktikum-threejs-06", "public", "textures", "langit_siang.jpg")
ASSET = "kloofendal_48d_partly_cloudy_puresky"
UA = {"User-Agent": "grafkom-asset-fetch"}
SUN_LUM = 6.0  # luminans linear di atas ini dianggap matahari/halo terang


def fetch_hdr():
    files = json.load(urllib.request.urlopen(urllib.request.Request(f"https://api.polyhaven.com/files/{ASSET}", headers=UA)))
    url = files["hdri"]["2k"]["hdr"]["url"]
    path = os.path.join(tempfile.gettempdir(), "grafkom_polyhaven", os.path.basename(url))
    if not os.path.isfile(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        print("unduh", url)
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA)) as r, open(path, "wb") as f:
            f.write(r.read())
    return path


def blur(a, r):
    """Blur kotak terpisah (horizontal membungkus, vertikal dijepit)."""
    k = 2 * r + 1
    out = a.copy()
    acc = sum(np.roll(out, s, axis=1) for s in range(-r, r + 1)) / k
    pad = np.pad(acc, ((r, r), (0, 0)) + ((0, 0),) * (a.ndim - 2), mode="edge")
    c = np.cumsum(pad, axis=0)
    c = np.concatenate([np.zeros_like(c[:1]), c], axis=0)
    return (c[k:] - c[:-k]) / k


def main():
    img = bpy.data.images.load(fetch_hdr())
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)[:, :, :3]  # baris 0 = bawah (nadir)
    sky = px[h // 2:].astype(np.float64)  # cakrawala -> zenit

    # matahari: piksel sangat terang, diperlebar, lalu diisi difusi dari sekelilingnya
    lum = sky @ np.array([0.2126, 0.7152, 0.0722])
    mask = blur((lum > SUN_LUM).astype(np.float64), 18) > 0.001
    fill = sky.copy()
    fill[mask] = np.median(sky[~mask], axis=0)
    for r in (24, 12, 6, 3):
        for _ in range(6):
            b = blur(fill, r)
            fill[mask] = b[mask]
    sky = fill
    print(f"[LANGIT] matahari dihapus: {mask.sum()} piksel")

    # 8 bit: persentil 99,5 jadi putih, kurva gamma sRGB
    k = 1.0 / np.percentile(sky @ np.array([0.2126, 0.7152, 0.0722]), 99.5)
    lin = np.clip(sky * k, 0, 1)
    srgb = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)

    hh = srgb.shape[0]
    out = bpy.data.images.new("langit_siang", w, hh, alpha=False)
    rgba = np.concatenate([srgb, np.ones((hh, w, 1))], axis=2).astype(np.float32)
    out.pixels.foreach_set(rgba.ravel())
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    out.filepath_raw = OUT
    out.file_format = "JPEG"
    bpy.context.scene.render.image_settings.quality = 88
    out.save(filepath=OUT, quality=88)
    print(f"[LANGIT] {OUT} {w}x{hh}, skala {k:.4f}")


main()
