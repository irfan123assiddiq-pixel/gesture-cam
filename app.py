"""GestureCam desktop. Run alongside the existing GestureCam modules."""
import hashlib
import os
import re
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog

import cv2
import numpy as np
from PIL import Image, ImageTk

import custom_gesture as cg
import gesture_control as gc
import sticker_overlay as so
import sticker_upload as upload

from pixel_ui import (BG, CARD, INK, MUTED, MINT, BUTTON, DARK, FONT, GOLD,
                    LILAC, PINK, logo, title, lettering, button, Inventory)
from head_filter import HeadTracker, Crown


def label(parent, text, size=10, color=INK, bold=False):
    return tk.Label(parent, text=text, fg=color, bg=parent["bg"],
                    font=(FONT, size, "bold" if bold else "normal"), bd=0)


def picture(frame, width, height):
    code = cv2.COLOR_BGRA2RGBA if frame.shape[2] == 4 else cv2.COLOR_BGR2RGB
    img = Image.fromarray(cv2.cvtColor(frame, code))
    scale = min(width / img.width, height / img.height)
    return ImageTk.PhotoImage(img.resize((max(1, int(img.width*scale)),
                                         max(1, int(img.height*scale))), Image.Resampling.BILINEAR))


class Stream:
    """Only the capture thread touches MediaPipe and the camera."""
    def __init__(self):
        self.stop = threading.Event()
        self.latest = self.error = None
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def run(self):
        camera = None
        try:
            import mediapipe as mp
            camera = cv2.VideoCapture(0)
            if not camera.isOpened():
                raise RuntimeError("Kamera tidak tersedia. Periksa izin kamera atau tutup aplikasi lain.")
            camera.set(3, 640)
            camera.set(4, 480)
            tracker = HeadTracker()
            with mp.solutions.face_detection.FaceDetection(
                    model_selection=0, min_detection_confidence=0.55) as detector, mp.solutions.hands.Hands(max_num_hands=2, model_complexity=0,
                                          min_detection_confidence=0.7,
                                          min_tracking_confidence=0.7) as hands:
                while not self.stop.is_set():
                    ok, frame = camera.read()
                    if not ok:
                        raise RuntimeError("Koneksi kamera terputus.")
                    frame = cv2.flip(frame, 1)
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    rgb.flags.writeable = False
                    data = hands.process(rgb)
                    faces = detector.process(rgb)
                    now = time.monotonic()
                    head = tracker.update(faces.detections, frame.shape, now)
                    self.latest = (now, frame, data.multi_hand_landmarks or [], head)
        except Exception as exc:
            self.error = str(exc)
        finally:
            if camera is not None:
                camera.release()


class Studio:
    def __init__(self, root):
        self.root = root
        root.title("GestureCam  /  Pixel Edition")
        root.configure(bg=BG)
        root.geometry(f"{min(1100, root.winfo_screenwidth()-32)}x{min(670, root.winfo_screenheight()-95)}")
        root.minsize(910, 600)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.poses = cg.load(so.FILES)
        self.hidden_path = cg.DATABASE.parent / "disabled_filters.txt"
        self.hidden = set()
        if self.hidden_path.exists():
            self.hidden = set(self.hidden_path.read_text(encoding="utf-8").splitlines()) & set(so.FILES)
        self.stream = self.recording = self.current = self.retiring = None
        self.last = 0
        self.photo = gc.CameraControl()
        self.mode = "Stiker"
        self.lines = tk.BooleanVar(value=False)
        self.size = tk.IntVar(value=75)
        self.gap = tk.IntVar(value=20)
        self.crown = Crown()
        self.pinned = False
        self.sky = Image.open(Path(__file__).with_name("pixel_sky.png")).convert("RGB")
        head = tk.Frame(root, bg=BG)
        head.pack(fill="x", padx=22, pady=16)
        logo(head)
        self.toggle = button(head, "Nyalakan kamera", self.camera, True)
        self.toggle.pack(side="right")
        self.power = label(head, "Kamera mati", 10, MUTED)
        self.power.pack(side="right", padx=16)
        body = tk.Frame(root, bg=BG)
        body.pack(fill="both", expand=True, padx=22, pady=(0, 18))
        right = tk.Frame(body, bg=CARD, width=310, highlightbackground="#594689", highlightthickness=3)
        right.pack(side="right", fill="y", padx=(16, 0))
        right.pack_propagate(False)
        left = tk.Frame(body, bg=BG)
        left.pack(side="left", fill="both", expand=True)
        bar = tk.Frame(left, bg=BG)
        bar.pack(fill="x", pady=(0, 10))
        self.tabs = {}
        for key in ("Stiker", "Foto"):
            b = button(bar, "  FILTER  " if key == "Stiker" else "  FOTO  ", lambda k=key: self.change(k))
            b.pack(side="left", padx=(0, 5))
            self.tabs[key] = b
        self.stats = label(bar, "", 10, MUTED)
        self.stats.pack(side="right")
        tk.Checkbutton(bar, text="Kerangka", variable=self.lines, bg=BG, fg=INK,
                       selectcolor=BUTTON, activebackground=BG, activeforeground=MINT,
                       font=(FONT, 10), highlightthickness=0).pack(side="right", padx=10)
        self.tools = tk.Frame(left, bg=BG)
        self.tools.pack(side="bottom", fill="x", pady=(10, 0))
        self.note = label(left, "", 10, MINT, True)
        self.note.pack(side="bottom", pady=(10, 0))
        self.view = tk.Canvas(left, bg=DARK, highlightthickness=4, highlightbackground="#795bc2",
                              width=1, height=1)
        self.view.pack(fill="both", expand=True)
        self.view.bind("<Configure>", lambda e: self.placeholder() if self.current is None else None)
        title(right, "INVENTORI")
        button(right, "+ REKAM GESTUR", self.register, True).pack(fill="x", padx=14, pady=10)
        self.restore = button(right, "Pulihkan bawaan", self.restore_defaults)
        self.restore.pack(side="bottom", fill="x", padx=14, pady=(0, 10))
        self.actions = tk.Frame(right, bg=CARD)
        self.actions.pack(side="bottom", fill="x", padx=14, pady=14)
        self.edit = button(self.actions, "Ganti stiker", self.edit_pose)
        self.edit.pack(side="left", fill="x", expand=True)
        self.delete = button(self.actions, "Hapus", self.delete_pose)
        self.delete.config(fg="#ffadad")
        self.delete.pack(side="right", padx=(6, 0))
        self.detail = label(right, "", 9, MUTED)
        self.detail.pack(side="bottom", pady=(8, 0))
        self.thumb = tk.Label(right, bg=CARD)
        self.thumb.pack(side="bottom", pady=(6, 0))
        box = tk.Frame(right, bg=CARD)
        box.pack(fill="both", expand=True, padx=14)
        scroll = tk.Scrollbar(box, width=10, bd=0, highlightthickness=0, bg=BUTTON,
                              troughcolor=CARD, activebackground=LILAC)
        def scroll_range(first, last):
            if float(first) <= 0 and float(last) >= 1:
                scroll.pack_forget()
            elif not scroll.winfo_manager():
                scroll.pack(side="right", fill="y", before=self.list)
            scroll.set(first, last)
        self.list = Inventory(box, self.selected)
        self.list.config(yscrollcommand=scroll_range)
        self.list.pack(fill="both", expand=True)
        scroll.config(command=self.list.yview)
        self.reload()
        self.change("Stiker")
        self.timer = root.after(20, self.tick)

    def reload(self, selected=None):
        self.images = so.load_stickers()
        upload.add_images(self.images, self.poses, cg.DATABASE.parent / "stickers")
        self.trigger = so.Trigger(self.poses)
        names = list(self.poses) + [n for n in so.FILES if n not in self.hidden]
        icons = [picture(self.images[self.image_key(n)], 32, 32) for n in names]
        self.list.set_items(names, icons, names.index(selected) if selected in names else 0)

        if not names:
            self.selected()

    def chosen(self):
        if not self.list.names:
            return None
        return self.list.names[self.list.index]

    def image_key(self, name):
        return name if name in self.images else self.poses[name]["sticker"]

    def selected(self, event=None):
        name = self.chosen()
        self.restore.config(text=f"Pulihkan bawaan ({len(self.hidden)})",
                            state="normal" if self.hidden and not self.recording else "disabled")
        self.delete.config(state="normal" if name and not self.recording else "disabled")
        if self.mode == "Stiker" and hasattr(self, "pin") and self.pin.winfo_exists():
            self.pin.config(state="normal" if name else "disabled",
                            text="Lepas" if self.pinned else "Sematkan")
        if not name:
            self.edit.config(state="disabled")
            self.thumb.config(image="")
            self.thumb.image = None
            self.detail.config(text="Inventori kosong")
            return
        row = self.poses.get(name)
        img = picture(self.images[self.image_key(name)], 72, 72)
        self.thumb.config(image=img)
        self.thumb.image = img
        desc = "Bawaan" if not row else "Kustom"
        filename = so.FILES[self.image_key(name)] if name not in self.poses else (
            row.get("label", so.FILES[row["sticker"]]) if not row.get("png") or name in self.images
            else "PNG hilang, memakai bawaan")
        self.detail.config(text=f"{desc}  /  {filename[:30]}")
        self.edit.config(state="normal" if row and not self.recording else "disabled")

    def placeholder(self):
        c = self.view
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        if min(w, h) < 10:
            return
        x, y = w//2, int(h*0.39)
        c.sky = ImageTk.PhotoImage(self.sky.resize((w,h), Image.Resampling.NEAREST))
        c.create_image(0, 0, image=c.sky, anchor="nw")
        unit = max(4, min(8, w//79, h//43))
        lettering(c, "GESTURECAM", x-30*unit, y-5*unit, unit, [INK]*7+[GOLD]*3)
        lettering(c, "*", x-35*unit, y-unit*3, max(2,unit//2), GOLD)
        lettering(c, "*", x+32*unit, y-unit*3, max(2,unit//2), GOLD)
        cy = y + 7*unit
        c.create_rectangle(x-104,cy-19,x+104,cy+23,fill=DARK,width=0,tags="play")
        c.create_rectangle(x-104,cy-21,x+104,cy+16,fill=MINT,width=0,tags="play")
        c.create_text(x,cy-2,text=">  MULAI KAMERA",font=(FONT,13,"bold"),
                      fill=DARK, tags="play")
        c.tag_bind("play","<Button-1>",lambda e: self.camera() if not self.stream else None)
        c.tag_bind("play","<Enter>",lambda e:c.config(cursor="hand2"))
        c.tag_bind("play","<Leave>",lambda e:c.config(cursor=""))

    def change(self, mode):
        if self.recording:
            return
        if self.mode != mode:
            self.photo.pose = None
            self.photo.deadline = None
        self.mode = mode
        self.trigger = so.Trigger(self.poses)
        self.icons = {k: picture(self.images[k], 62, 62) for k in so.FILES}
        for k, b in self.tabs.items():
            b.config(bg=MINT if k == mode else BUTTON, fg=DARK if k == mode else INK)
        for w in self.tools.winfo_children():
            w.destroy()
        if mode == "Stiker":
            for caption, var, low, high in [("Ukuran",self.size,30,150),("Jarak",self.gap,0,50)]:
                label(self.tools, caption, 10, MUTED).pack(side="left")
                tk.Scale(self.tools, from_=low, to=high, resolution=5, orient="horizontal",
                         length=68, bg=BG, troughcolor=BUTTON, fg=MINT, activebackground=GOLD,
                         highlightthickness=0, bd=0, variable=var, sliderlength=18
                         ).pack(side="left", fill="x", expand=True, padx=8)
            self.pin = button(self.tools, "Lepas" if self.pinned else "Sematkan", self.preview, True)
            self.pin.pack(side="right")
            self.selected()
            self.note.config(text="Pilih filter lalu klik Sematkan, atau gunakan gestur.")
        else:
            for text, cmd in [("Ambil foto", self.capture), ("Simpan", self.save_photo),
                              ("Ulang", self.reset_photo), ("Folder foto", self.folder)]:
                button(self.tools, text, cmd, text == "Ambil foto").pack(side="left", padx=(0, 5))
            self.note.config(text=self.photo.status(time.monotonic()) if self.stream else "Nyalakan kamera untuk mengambil foto.")
        if self.current is None:
            self.placeholder()

    def preview(self):
        if not self.chosen():
            return
        if not self.stream:
            self.camera()
        if not self.stream:
            return
        self.pinned = not self.pinned
        self.notice = (0, "")
        self.trigger = so.Trigger(self.poses)
        self.pin.config(text="Lepas" if self.pinned else "Sematkan")

    def camera(self):
        if self.stream:
            self.stop()
        elif self.retiring and self.retiring.thread.is_alive():
            self.power.config(text="Tunggu kamera ditutup")
        else:
            self.stream = Stream()
            self.power.config(text="Menghubungkan...")
            self.toggle.config(text="Matikan kamera", bg=BUTTON, fg=INK)

    def stop(self):
        if self.stream:
            self.stream.stop.set()
            self.retiring, self.stream = self.stream, None
        self.current = None
        self.pinned = False
        self.last = 0
        self.photo.deadline = None
        self.photo.pose = None
        if self.retiring:
            self.retiring.latest = None
        self.view.image = None
        self.power.config(text="Kamera mati", fg=MUTED)
        self.toggle.config(text="Nyalakan kamera", bg=MINT, fg=DARK)
        self.stats.config(text="")
        self.cancel()
        self.placeholder()

    def close(self):
        if self.photo.photo is not None and not messagebox.askyesno(
                "Tutup GestureCam", "Keluar tanpa menyimpan foto?"):
            return
        if self.stream:
            self.stream.stop.set()
            self.stream.thread.join(timeout=1)
        self.root.after_cancel(self.timer)
        self.root.destroy()

    def capture(self):
        if self.current is None:
            self.note.config(text="Nyalakan kamera untuk mengambil foto.")
        elif self.photo.photo is None:
            self.photo.deadline = None
            self.photo.capture(self.current, time.monotonic())

    def save_photo(self):
        if self.photo.photo is not None:
            self.photo.save(time.monotonic())
            self.note.config(text=self.photo.message)

    def reset_photo(self):
        self.photo = gc.CameraControl()
        self.photo.ready_at = time.monotonic() + 0.8

    def folder(self):
        gc.PHOTO_DIR.mkdir(exist_ok=True)
        os.startfile(str(gc.PHOTO_DIR))

    def choose(self, fallback):
        dialog = tk.Toplevel(self.root)
        dialog.title("Pilih stiker")
        dialog.configure(bg=CARD)
        dialog.transient(self.root)
        dialog.resizable(False, False)
        dialog.geometry(f"+{self.root.winfo_rootx()+200}+{self.root.winfo_rooty()+140}")
        result = {}
        def pick(key):
            result["sticker"] = key
            dialog.destroy()

        def browse():
            path = filedialog.askopenfilename(parent=dialog, title="Pilih gambar",
                                              filetypes=[("PNG", "*.png")])
            if not path:
                return
            try:
                image = upload.read_png(Path(path))
                ok, encoded = cv2.imencode(".png", image)
                if not ok:
                    raise ValueError("Gagal mengubah format gambar.")
                name = hashlib.sha256(encoded).hexdigest() + ".png"
                folder = cg.DATABASE.parent / "stickers"
                folder.mkdir(parents=True, exist_ok=True)
                temp = folder / (name + ".tmp")
                temp.write_bytes(encoded.tobytes())
                temp.replace(folder / name)
                result.update(png=name, label=Path(path).name)
                pick(fallback)
            except (OSError, ValueError, cv2.error) as exc:
                messagebox.showerror("Impor gagal", str(exc), parent=dialog)

        label(dialog, "Pilih stiker untuk gestur", 14, INK, True).pack(pady=16)
        row = tk.Frame(dialog, bg=CARD)
        row.pack(padx=12)
        for key in so.FILES:
            b = button(row, "", lambda k=key: pick(k))
            b.config(image=self.icons[key])
            b.pack(side="left", padx=4)
        button(dialog, "Pilih PNG dari komputer", browse, True).pack(fill="x", padx=16, pady=16)
        dialog.grab_set()
        dialog.wait_window()
        return result

    def commit(self, data, selected=None):
        try:
            cg.save(data)
        except OSError as exc:
            messagebox.showerror("Tidak bisa menyimpan", str(exc))
            return False
        self.poses = data
        self.reload(selected)
        return True

    def edit_pose(self):
        name = self.chosen()
        if name in self.poses:
            row = self.poses[name]
            choice = self.choose(row["sticker"])
            if choice:
                self.commit({**self.poses, name: dict(choice, samples=row["samples"])}, name)

    def set_hidden(self, hidden):
        try:
            self.hidden_path.parent.mkdir(parents=True, exist_ok=True)
            temp = self.hidden_path.with_suffix(".tmp")
            temp.write_text("\n".join(sorted(hidden)), encoding="utf-8")
            temp.replace(self.hidden_path)
        except OSError as exc:
            messagebox.showerror("Tidak bisa menyimpan", str(exc))
            return
        self.pinned = False
        self.hidden = hidden
        self.reload()

    def restore_defaults(self):
        if self.hidden and not self.recording and messagebox.askyesno(
                "Pulihkan bawaan", "Aktifkan kembali semua filter bawaan yang dihapus?"):
            self.set_hidden(set())

    def delete_pose(self):
        name = self.chosen()
        if self.recording or not name:
            return
        if name in so.FILES:
            if messagebox.askyesno("Hapus filter bawaan",
                    f"Hapus {name} dari inventori dan matikan pemicu filternya?\n"
                    "Kamu bisa mengaktifkannya lagi melalui Pulihkan bawaan."):
                self.set_hidden(self.hidden | {name})
        elif name in self.poses and messagebox.askyesno("Konfirmasi", f"Hapus gestur {name}?"):
            self.pinned = False
            self.commit({k: v for k, v in self.poses.items() if k != name})

    def register(self):
        if self.recording:
            return
        name = simpledialog.askstring("Gestur baru", "Nama gestur (maksimal 24 karakter)", parent=self.root)
        if name is None:
            return
        name = name.strip()
        if (not re.fullmatch(r"[A-Za-z0-9 _-]{1,24}", name)
                or name.lower() in {k.lower() for k in [*so.FILES, *self.poses]}):
            messagebox.showwarning("Nama tidak valid", "Pakai nama unik: huruf, angka, spasi, - atau _.")
            return
        choice = self.choose("Open Palm")
        if not choice:
            return
        if not self.stream:
            self.camera()
        if not self.stream:
            return
        self.change("Stiker")
        self.notice = (0, "")
        self.recording = (name, choice)
        self.samples = []
        self.start = None
        self.selected()
        for w in self.tools.winfo_children():
            w.destroy()
        label(self.tools, "Rekam  /  " + name, 11, INK, True).pack(side="left")
        button(self.tools, "Batal", self.cancel).pack(side="right")
        self.note.config(text="Tunjukkan satu tangan.")

    def cancel(self):
        self.recording = None
        self.selected()
        self.change(self.mode)

    def collect(self, vector, now):
        if vector is None:
            self.start = None
            self.samples.clear()
            return "Tunjukkan satu tangan lebih dekat ke kamera."
        if self.start is None:
            self.start = now
        if now - self.start < 2:
            return f"Siapkan pose dalam {2 - now + self.start:.1f} detik"
        if self.samples and cg.distance(self.samples[0], vector)[0] > cg.LIMIT:
            self.samples.clear()
            self.start = None
            return "Pose berubah. Ulangi dengan tangan stabil."
        if not self.samples or now - self.sample_time >= 0.055:
            self.samples.append(vector)
            self.sample_time = now
        if len(self.samples) < cg.COUNT:
            return f"Tahan pose  /  {len(self.samples)} dari {cg.COUNT} sampel"
        name, choice = self.recording
        self.cancel()
        center = np.median(self.samples, axis=0)
        for other, row in self.poses.items():
            if np.median(cg.distance(row["samples"], center)) < cg.LIMIT:
                return f"Terlalu mirip {other}. Coba pose lain."
        choice["samples"] = np.round(self.samples, 5).tolist()
        if self.commit({**self.poses, name: choice}, name):
            return f"{name} tersimpan. Lepaskan tangan lalu coba pose tadi."
        return "Gestur gagal disimpan."

    def render(self, now, raw, found, face=None):
        self.current = raw
        frame = raw.copy()
        h, w = frame.shape[:2]
        points = found[0].landmark if len(found) == 1 else None
        vector = cg.features(points, w/h) if points else None
        pose = gc.recognize_gesture(points) if points else None
        if self.lines.get() and found:
            import mediapipe as mp
            for hand in found:
                mp.solutions.drawing_utils.draw_landmarks(frame, hand, mp.solutions.hands.HAND_CONNECTIONS)
        if self.recording:
            note = self.collect(vector, now)
            if not self.recording:
                self.notice = (now + 3, note)
        elif self.mode == "Foto":
            self.photo.update(pose, now, raw)
            note = self.photo.status(now)
            if self.photo.photo is not None:
                frame[-h//3:, -w//3:] = cv2.resize(self.photo.photo, (w-w*2//3, h-h*2//3))
        else:
            pose = cg.match(self.poses, vector) or pose
            if pose in self.hidden:
                pose = None
            active = self.chosen() if self.pinned else self.trigger.update(pose, now)
            note = "Tahan pose 0,4 detik atau sematkan filter." if len(found)<2 else "Gunakan satu tangan."
            if not self.list.names:
                note = "Rekam gestur atau pulihkan filter bawaan."
            elif face is None:
                note = "Wajah belum terdeteksi. Hadapkan wajah ke kamera."
            if active:
                warning = self.crown.paint(frame, self.images[self.image_key(active)],
                                           face, self.size.get(), self.gap.get())
                duration = "Disematkan" if self.pinned else f"{self.trigger.end-now:.1f} detik"
                note = warning or f"{active}   /   {duration}"
            elif face and pose and pose == self.trigger.last:
                note = "Lepaskan pose untuk mengulang."
            until, message = getattr(self, "notice", (0, ""))
            if now < until:
                note = message
        self.note.config(text=note)
        fps = round(1 / max(0.001, now-self.last)) if self.last else 0
        self.last = now
        self.stats.config(text=f"{pose or '–'}   /   {len(found)} tangan   /   {fps} FPS")
        self.power.config(text="Kamera aktif", fg=MINT)
        c = self.view
        cw, ch = c.winfo_width(), c.winfo_height()
        c.config(cursor="")
        c.image = picture(frame, max(1, cw-8), max(1, ch-8))
        c.delete("all")
        c.create_image(cw//2, ch//2, image=c.image)
        for x, dx in [(9,1),(cw-9,-1)]:
            for y, dy in [(9,1),(ch-9,-1)]:
                c.create_line(x+dx*17,y,x,y,x,y+dy*17,width=4,fill=MINT if face else LILAC)

    def tick(self):
        try:
            if self.stream and self.stream.error:
                raise RuntimeError(self.stream.error)
            if self.stream and self.root.grab_current() is None:
                packet = self.stream.latest
                if packet and packet[0] > self.last:
                    self.render(*packet)
        except Exception as exc:
            self.stop()
            messagebox.showerror("GestureCam", str(exc))
        self.timer = self.root.after(16, self.tick)


if __name__ == "__main__":
    window = tk.Tk()
    try:
        Studio(window)
    except Exception as error:
        messagebox.showerror("Gagal membuka GestureCam", str(error))
        window.destroy()
    else:
        window.mainloop()
