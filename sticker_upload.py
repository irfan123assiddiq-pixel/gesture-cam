"""Impor gambar ke profil lokal GestureCam tanpa mengubah berkas asli."""
import hashlib
from pathlib import Path
import re
from PIL import Image, ImageOps

import cv2
import numpy as np


def select_file():
    try:
        import tkinter as tk
        from tkinter import filedialog
    except ImportError:
        return input_path()
    try:
        root = tk.Tk()
        try:
            root.withdraw()
            root.attributes("-topmost", True)
            path = filedialog.askopenfilename(
                parent=root, title="Pilih stiker", filetypes=FORMATS)
            return Path(path) if path else None
        finally:
            root.destroy()
    except tk.TclError:
        return input_path()


def input_path():
    value = input("Lokasi gambar (Enter untuk batal): ").strip().strip('"')
    return Path(value).expanduser() if value else None


FORMATS = [("Gambar", "*.jpg *.jpeg *.jfif *.png *.webp *.gif *.bmp *.tif *.tiff *.ico *.avif *.heic *.heif"),
           ("Semua berkas", "*.*")]


def read_png(path):
    """Read any raster format installed in Pillow, returning 8-bit BGRA."""
    if path.stat().st_size > 25 * 1024 * 1024:
        raise ValueError("Ukuran maksimum 25 MB.")
    try:
        with Image.open(path) as source:
            if source.width * source.height > 40_000_000:
                raise ValueError("Resolusi maksimum 40 megapiksel.")
            source.seek(0)
            source.thumbnail((768, 768), Image.Resampling.LANCZOS)
            rgba = ImageOps.exif_transpose(source).convert("RGBA")
            if not rgba.getchannel("A").getbbox():
                raise ValueError("Gambar sepenuhnya transparan.")
            return cv2.cvtColor(np.asarray(rgba), cv2.COLOR_RGBA2BGRA)
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError("Format gambar belum didukung atau berkas rusak.") from exc


def choose(files, folder, fallback="Open Palm"):
    keys = list(files)
    for i, key in enumerate(keys, 1):
        print(i, files[key])
    print("5 Pilih gambar dari komputer")
    number = input("Nomor stiker (Enter untuk batal): ").strip()
    if number in ("1", "2", "3", "4"):
        return {"sticker": keys[int(number)-1]}
    if number != "5":
        return None
    try:
        source = select_file()
        if not source:
            return None
        image = read_png(source)
        if image[:, :, 3].min() == 255:
            print("Gambar tanpa transparansi. Latar gambar akan ikut tampil.")
        ok, encoded = cv2.imencode(".png", image)
        if not ok:
            raise ValueError("Tidak bisa menyimpan PNG.")
        filename = hashlib.sha256(encoded).hexdigest() + ".png"
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / filename
        temp = target.with_suffix(".tmp")
        temp.write_bytes(encoded.tobytes())
        temp.replace(target)
        return {"sticker": fallback, "png": filename, "label": source.name}
    except (OSError, ValueError, cv2.error) as exc:
        print("Impor gagal:", exc)
        return None


def add_images(images, poses, folder):
    cache = {}
    for name, row in poses.items():
        filename = row.get("png")
        if not filename:
            continue
        try:
            if not isinstance(filename, str) or not re.fullmatch(r"[0-9a-f]{64}\.png", filename):
                raise ValueError("Nama berkas tidak valid")
            if filename not in cache:
                cache[filename] = read_png(folder / filename)
            images[name] = cache[filename]
        except (OSError, ValueError, cv2.error) as exc:
            print(f"PNG {name} tidak tersedia, memakai stiker bawaan. {exc}")
