"""Impor PNG ke profil lokal GestureCam tanpa mengubah berkas asli."""
import hashlib
from pathlib import Path
import re
import struct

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
                parent=root, title="Pilih stiker PNG", filetypes=[("PNG", "*.png")])
            return Path(path) if path else None
        finally:
            root.destroy()
    except tk.TclError:
        return input_path()


def input_path():
    value = input("Lokasi file PNG (Enter untuk batal): ").strip().strip('"')
    return Path(value).expanduser() if value else None


def read_png(path):
    if path.suffix.lower() != ".png":
        raise ValueError("Pilih file .png")
    with path.open("rb") as stream:
        raw = stream.read(10 * 1024 * 1024 + 1)
    if len(raw) > 10 * 1024 * 1024:
        raise ValueError("Ukuran maksimum 10 MB.")
    if len(raw) < 33 or raw[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR":
        raise ValueError("File bukan PNG yang valid.")
    w, h = struct.unpack(">II", raw[16:24])
    if not 0 < max(w, h) <= 4096 or not min(w, h):
        raise ValueError("Dimensi maksimum 4096 x 4096.")
    image = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_UNCHANGED)
    if image is None:
        raise ValueError("PNG rusak atau tidak terbaca.")
    if image.dtype == np.uint16:
        image = (image // 257).astype(np.uint8)
    if image.ndim == 2:
        image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGRA)
    elif image.shape[2] == 3:
        image = cv2.cvtColor(image, cv2.COLOR_BGR2BGRA)
    if not image[:, :, 3].any():
        raise ValueError("Gambar sepenuhnya transparan.")
    if max(w, h) > 768:
        scale = 768 / max(w, h)
        image = cv2.resize(image, (max(1, round(w*scale)), max(1, round(h*scale))),
                           interpolation=cv2.INTER_AREA)
    return image


def choose(files, folder, fallback="Open Palm"):
    keys = list(files)
    for i, key in enumerate(keys, 1):
        print(i, files[key])
    print("5 Pilih PNG dari komputer")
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
            print("PNG tanpa transparansi. Latar gambar akan ikut tampil.")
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
