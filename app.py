"""GestureCam desktop. Run alongside the existing GestureCam modules."""
import hashlib
import json
from live_filters import Live, LEVELS, locations, palm_x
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
from head_filter import HeadTracker
from pixel_ui import apply_icon
from virtual_camera import VirtualCamera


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
                raise RuntimeError("Camera unavailable. Check camera permissions or close other camera apps.")
            camera.set(3, 640)
            camera.set(4, 480)
            camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            tracker = HeadTracker()
            with mp.solutions.face_detection.FaceDetection(
                    model_selection=0, min_detection_confidence=0.48) as detector, mp.solutions.hands.Hands(max_num_hands=2, model_complexity=0,
                                          min_detection_confidence=0.48,
                                          min_tracking_confidence=0.5) as hands:
                while not self.stop.is_set():
                    ok, frame = camera.read()
                    if not ok:
                        raise RuntimeError("Camera disconnected.")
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
        root.title("GestureCam")
        apply_icon(root)
        root.configure(bg=BG)
        root.geometry(f"{min(1100, root.winfo_screenwidth()-32)}x{min(670, root.winfo_screenheight()-95)}")
        root.minsize(910, 600)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.poses = cg.load(so.FILES)
        self.preference = cg.DATABASE.parent / "tolerance.txt"
        self.tolerance = 80
        self.pending = None
        if self.preference.is_file():
            saved = self.preference.read_text(encoding="utf-8").strip()
            self.tolerance = LEVELS.get(saved, 80)
            if saved.isdecimal() and len(saved) <= 3:
                self.tolerance = min(100, int(saved))
        self.hidden_path = cg.DATABASE.parent / "disabled_filters.txt"
        self.hidden = set()
        if self.hidden_path.exists():
            self.hidden = set(self.hidden_path.read_text(encoding="utf-8").splitlines()) & set(so.FILES)
        self.stream = self.recording = self.current = self.retiring = None
        self.last = 0
        self.photo = gc.CameraControl()
        self.mode = "Filter"
        self.lines = tk.BooleanVar(value=False)
        self.size = tk.IntVar(value=75)
        self.gap = tk.IntVar(value=20)
        self.overrides_path = cg.DATABASE.parent / "basic_images.json"
        self.overrides = {}
        if self.overrides_path.exists():
            self.overrides = json.loads(self.overrides_path.read_text(encoding="utf-8"))
        self.pinned = False
        self.sky = Image.open(Path(__file__).with_name("pixel_sky.png")).convert("RGB")
        head = tk.Frame(root, bg=BG)
        head.pack(fill="x", padx=22, pady=16)
        logo(head)
        self.toggle = button(head, "Start camera", self.camera, True)
        self.toggle.pack(side="right")
        self.output = None
        self.virtual_btn = button(head, "Start virtual cam", self.toggle_output)
        self.virtual_btn.config(state="disabled", padx=7)
        self.virtual_btn.pack(side="right", padx=(0,8))
        self.power = label(head, "Camera off", 10, MUTED)
        self.power.pack(side="right", padx=7)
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
        for key in ("Filter", "Photo"):
            b = button(bar, "  FILTER  " if key == "Filter" else "  PHOTO  ", lambda k=key: self.change(k))
            b.pack(side="left", padx=(0, 5))
            self.tabs[key] = b
        self.stats = label(bar, "", 10, MUTED)
        self.stats.pack(side="right")
        tk.Checkbutton(bar, text="Landmarks", variable=self.lines, bg=BG, fg=INK,
                       selectcolor=BUTTON, activebackground=BG, activeforeground=MINT,
                       font=(FONT, 10), highlightthickness=0).pack(side="right", padx=10)
        self.tools = tk.Frame(left, bg=BG)
        self.tools.pack(side="bottom", fill="x", pady=(10, 0))
        self.levels = tk.Frame(left, bg=BG)
        self.note = label(left, "", 10, MINT, True)
        self.note.pack(side="bottom", pady=(10, 0))
        self.view = tk.Canvas(left, bg=DARK, highlightthickness=4, highlightbackground="#795bc2",
                              width=1, height=1)
        self.view.pack(fill="both", expand=True)
        self.view.bind("<Configure>", lambda e: self.placeholder() if self.current is None else None)
        title(right, "INVENTORY")
        recording_bar = tk.Frame(right, bg=CARD)
        recording_bar.pack(fill="x", padx=12, pady=9)
        button(recording_bar, "+ New gesture", self.register, True).pack(side="left", expand=True, fill="x")
        self.redo = button(recording_bar, "Re-record", self.rerecord)
        self.redo.config(padx=4)
        self.redo.pack(side="right", padx=(4,0))
        self.restore = button(right, "Restore defaults", self.restore_defaults)
        self.restore.pack(side="bottom", fill="x", padx=14, pady=(0, 10))
        self.actions = tk.Frame(right, bg=CARD)
        self.actions.pack(side="bottom", fill="x", padx=14, pady=14)
        self.edit = button(self.actions, "Change sticker", self.edit_pose)
        self.edit.pack(side="left", fill="x", expand=True)
        self.delete = button(self.actions, "Delete", self.delete_pose)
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
        self.change("Filter")
        self.timer = root.after(20, self.tick)

    def reload(self, selected=None):
        self.images = so.load_stickers()
        self.originals = dict(self.images)
        for name, row in self.poses.items():
            self.images[name] = self.originals[row["sticker"]]
        upload.add_images(self.images, self.overrides, cg.DATABASE.parent / "stickers")
        upload.add_images(self.images, self.poses, cg.DATABASE.parent / "stickers")
        self.trigger = Live(self.poses, self.tolerance)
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
        self.restore.config(text=f"Restore defaults ({len(self.hidden)})",
                            state="normal" if self.hidden and not self.recording else "disabled")
        self.redo.config(state="normal" if name in self.poses and not self.recording else "disabled")
        self.delete.config(state="normal" if name and not self.recording else "disabled")
        if self.mode == "Filter" and hasattr(self, "pin") and self.pin.winfo_exists():
            self.pin.config(state="normal" if name else "disabled",
                            text="Unpin" if self.pinned else "Pin")
        if not name:
            self.edit.config(state="disabled")
            self.thumb.config(image="")
            self.thumb.image = None
            self.detail.config(text="Inventory is empty")
            return
        row = self.poses.get(name)
        img = picture(self.images[self.image_key(name)], 72, 72)
        self.thumb.config(image=img)
        self.thumb.image = img
        desc = "Default" if not row else ("Two hands" if "partner" in row else "Custom")
        filename = so.FILES[self.image_key(name)] if name not in self.poses else (
            row.get("label", so.FILES[row["sticker"]]) if not row.get("png") or self.images[name] is not self.originals[row["sticker"]]
            else "Missing PNG, using default")
        if name in self.overrides:
            filename = self.overrides[name]["label"]
        self.detail.config(text=f"{desc}  /  {filename[:30]}")
        self.edit.config(state="normal" if not self.recording else "disabled")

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
        c.create_text(x,cy-2,text=">  START CAMERA",font=(FONT,13,"bold"),
                      fill=DARK, tags="play")
        c.tag_bind("play","<Button-1>",lambda e: self.camera() if not self.stream else None)
        c.tag_bind("play","<Enter>",lambda e:c.config(cursor="hand2"))
        c.tag_bind("play","<Leave>",lambda e:c.config(cursor=""))

    def set_tolerance(self, value):
        self.tolerance = int(float(value))
        self.trigger.set_level(self.tolerance)
        self.percent.config(text=f"{self.tolerance}%")
        if self.pending is not None:
            self.root.after_cancel(self.pending)
        self.pending = self.root.after(220, self.save_level)

    def save_level(self):
        self.pending = None
        try:
            self.preference.parent.mkdir(exist_ok=True, parents=True)
            self.preference.write_text(str(self.tolerance), encoding="utf-8")
        except OSError:
            messagebox.showwarning("Tolerance", "This setting applies to the current session only.")

    def change(self, mode):
        if self.recording:
            return
        if self.mode != mode:
            self.photo.pose = None
            self.photo.deadline = None
        self.mode = mode
        self.trigger = Live(self.poses, self.tolerance)
        self.icons = {k: picture(self.originals[k], 62, 62) for k in so.FILES}
        for k, b in self.tabs.items():
            b.config(bg=MINT if k == mode else BUTTON, fg=DARK if k == mode else INK)
        for w in self.tools.winfo_children() + self.levels.winfo_children():
            w.destroy()
        self.levels.pack_forget()
        if mode == "Filter":
            self.levels.pack(side="bottom", before=self.note, fill="x", pady=(6, 0))
            label(self.levels, "Tolerance", 10, INK, True).pack(side="left")
            self.percent = label(self.levels, f"{self.tolerance}%", 11, MINT, True)
            self.percent.config(width=5)
            self.percent.pack(side="left", padx=(2,10))
            label(self.levels, "Strict", 10, MUTED).pack(side="left")
            label(self.levels, "Loose", 10, MUTED).pack(side="right")
            self.slider = tk.Scale(self.levels, from_=0, to=100, orient="horizontal",
                                   showvalue=False, resolution=1, bg=LILAC, troughcolor=BUTTON,
                                   activebackground=MINT, highlightthickness=0, bd=0,
                                   sliderlength=20, width=13)
            self.slider.set(self.tolerance)
            self.slider.config(command=self.set_tolerance)
            self.slider.pack(side="left", fill="x", expand=True, padx=9)
            for caption, var, low, high in [("Size",self.size,30,150),("Gap",self.gap,0,50)]:
                label(self.tools, caption, 10, MUTED).pack(side="left")
                tk.Scale(self.tools, from_=low, to=high, resolution=5, orient="horizontal",
                         length=68, bg=BG, troughcolor=BUTTON, fg=MINT, activebackground=GOLD,
                         highlightthickness=0, bd=0, variable=var, sliderlength=18
                         ).pack(side="left", fill="x", expand=True, padx=8)
            self.pin = button(self.tools, "Unpin" if self.pinned else "Pin", self.preview, True)
            self.pin.pack(side="right")
            self.selected()
            self.note.config(text="Use a gesture or select a filter and click Pin.")
        else:
            for text, cmd in [("Take photo", self.capture), ("Save", self.save_photo),
                              ("Retake", self.reset_photo), ("Open folder", self.folder)]:
                button(self.tools, text, cmd, text == "Take photo").pack(side="left", padx=(0, 5))
            self.note.config(text=self.photo.status(time.monotonic()).replace("R: retake", "Click Retake") if self.stream else "Start the camera to take a photo.")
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
        self.trigger = Live(self.poses, self.tolerance)
        self.pin.config(text="Unpin" if self.pinned else "Pin")

    def toggle_output(self):
        if self.output is not None:
            self.stop_output()
        elif self.stream and self.current is not None and not self.recording:
            h, w = self.current.shape[:2]
            self.output = VirtualCamera(w, h)
            self.virtual_btn.config(text="Cancel virtual cam", bg=GOLD, fg=DARK)

    def stop_output(self):
        if self.output is not None:
            self.output.close()
            self.output = None
        if self.current is not None:
            self.power.config(text="Camera on", fg=MINT)
        self.virtual_btn.config(text="Start virtual cam", bg=BUTTON, fg=INK,
                                state="normal" if self.current is not None and not self.recording else "disabled")

    def camera(self):
        if self.stream:
            self.stop()
        elif self.retiring and self.retiring.thread.is_alive():
            self.power.config(text="Closing camera...")
        else:
            self.stream = Stream()
            self.power.config(text="Connecting...")
            self.toggle.config(text="Stop camera", bg=BUTTON, fg=INK)

    def stop(self):
        if self.stream:
            self.stream.stop.set()
            self.retiring, self.stream = self.stream, None
        self.current = None
        self.stop_output()
        self.pinned = False
        self.last = 0
        self.photo.deadline = None
        self.photo.pose = None
        if self.retiring:
            self.retiring.latest = None
        self.view.image = None
        self.power.config(text="Camera off", fg=MUTED)
        self.toggle.config(text="Start camera", bg=MINT, fg=DARK)
        self.stats.config(text="")
        self.cancel()
        self.placeholder()

    def close(self):
        if self.photo.photo is not None and not messagebox.askyesno(
                "Close GestureCam", "Exit without saving your photo?"):
            return
        self.stop_output()
        if self.stream:
            self.stream.stop.set()
            self.stream.thread.join(timeout=1)
        if self.pending is not None:
            self.root.after_cancel(self.pending)
            self.save_level()
        self.root.after_cancel(self.timer)
        self.root.destroy()

    def capture(self):
        if self.current is None:
            self.note.config(text="Start the camera to take a photo.")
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

    def choose(self, fallback, basic=False):
        dialog = tk.Toplevel(self.root)
        apply_icon(dialog)
        dialog.title("Choose a sticker")
        dialog.configure(bg=CARD)
        dialog.transient(self.root)
        dialog.resizable(False, False)
        dialog.geometry(f"+{self.root.winfo_rootx()+200}+{self.root.winfo_rooty()+140}")
        result = {}
        def pick(key):
            result["sticker"] = key
            dialog.destroy()

        def browse():
            path = filedialog.askopenfilename(parent=dialog, title="Choose an image",
                                              filetypes=upload.FORMATS)
            if not path:
                return
            try:
                image = upload.read_png(Path(path))
                ok, encoded = cv2.imencode(".png", image)
                if not ok:
                    raise ValueError("Could not convert the image.")
                name = hashlib.sha256(encoded).hexdigest() + ".png"
                folder = cg.DATABASE.parent / "stickers"
                folder.mkdir(parents=True, exist_ok=True)
                temp = folder / (name + ".tmp")
                temp.write_bytes(encoded.tobytes())
                temp.replace(folder / name)
                result.update(png=name, label=Path(path).name)
                pick(fallback)
            except (OSError, ValueError, cv2.error) as exc:
                messagebox.showerror("Import failed", str(exc), parent=dialog)

        label(dialog, "Choose a sticker for this gesture", 14, INK, True).pack(pady=16)
        row = tk.Frame(dialog, bg=CARD)
        row.pack(padx=12)
        if basic:
            button(row, "Restore original image", lambda: pick(fallback)).pack()
        for key in ([] if basic else so.FILES):
            b = button(row, "", lambda k=key: pick(k))
            b.config(image=self.icons[key])
            b.pack(side="left", padx=4)
        button(dialog, "Browse for an image", browse, True).pack(fill="x", padx=16, pady=16)
        dialog.grab_set()
        dialog.wait_window()
        return result

    def commit(self, data, selected=None):
        try:
            cg.save(data)
        except OSError as exc:
            messagebox.showerror("Could not save", str(exc))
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
                if "positions" in row:
                    choice["positions"] = row["positions"]
                if "partner" in row:
                    choice["partner"] = row["partner"]
                self.commit({**self.poses, name: dict(choice, samples=row["samples"])}, name)
        elif name in so.FILES:
            choice = self.choose(name, basic=True)
            if not choice:
                return
            data = dict(self.overrides)
            if "png" in choice:
                data[name] = choice
            else:
                data.pop(name, None)
            try:
                self.overrides_path.parent.mkdir(parents=True, exist_ok=True)
                temp = self.overrides_path.with_suffix(".tmp")
                temp.write_text(json.dumps(data), encoding="utf-8")
                temp.replace(self.overrides_path)
            except OSError as exc:
                messagebox.showerror("Save failed", str(exc))
                return
            self.overrides = data
            self.reload(name)
            self.change(self.mode)

    def set_hidden(self, hidden):
        try:
            self.hidden_path.parent.mkdir(parents=True, exist_ok=True)
            temp = self.hidden_path.with_suffix(".tmp")
            temp.write_text("\n".join(sorted(hidden)), encoding="utf-8")
            temp.replace(self.hidden_path)
        except OSError as exc:
            messagebox.showerror("Could not save", str(exc))
            return
        self.pinned = False
        self.hidden = hidden
        self.reload()

    def restore_defaults(self):
        if self.hidden and not self.recording and messagebox.askyesno(
                "Restore defaults", "Restore all removed default filters?"):
            self.set_hidden(set())

    def delete_pose(self):
        name = self.chosen()
        if self.recording or not name:
            return
        if name in so.FILES:
            if messagebox.askyesno("Remove default filter",
                    f"Delete {name} from your inventory and disable its gesture?\n"
                    "To bring it back, click Restore defaults."):
                self.set_hidden(self.hidden | {name})
        elif name in self.poses and messagebox.askyesno("Confirm", f"Delete gesture {name}?"):
            self.pinned = False
            self.commit({k: v for k, v in self.poses.items() if k != name})

    def register(self):
        if self.recording:
            return
        name = simpledialog.askstring("New gesture", "Gesture name (up to 24 characters)", parent=self.root)
        if name is None:
            return
        name = name.strip()
        if (not re.fullmatch(r"[A-Za-z0-9 _-]{1,24}", name)
                or name.lower() in {k.lower() for k in [*so.FILES, *self.poses]}):
            messagebox.showwarning("Invalid name", "Use a unique name with letters, numbers, spaces, - or _.")
            return
        choice = self.choose("Open Palm")
        if not choice:
            return
        self.begin(name, choice)

    def rerecord(self):
        name = self.chosen()
        if self.recording or name not in self.poses:
            return
        choice = {k:v for k,v in self.poses[name].items()
                  if k not in ("samples", "partner", "positions")}
        self.begin(name, choice)

    def begin(self, name, choice):
        if self.output is not None:
            if not messagebox.askokcancel("New gesture", "Recording stops the virtual camera. Start it again when you finish."):
                return
            self.stop_output()
        self.virtual_btn.config(state="disabled")
        self.coords = []
        if not self.stream:
            self.camera()
        if not self.stream:
            return
        self.pinned = False
        self.change("Filter")
        self.notice = (0, "")
        self.levels.pack_forget()
        self.recording = (name, choice)
        self.samples = []
        self.start = None
        self.selected()
        for w in self.tools.winfo_children():
            w.destroy()
        label(self.tools, "Recording  /  " + name, 11, INK, True).pack(side="left")
        button(self.tools, "Cancel", self.cancel).pack(side="right")
        self.note.config(text="Show one or both hands.")

    def cancel(self):
        self.recording = None
        self.selected()
        self.change(self.mode)

    def collect(self, vectors, now, positions):
        if positions is None and vectors:
            self.samples.clear()
            self.coords.clear()
            self.start = None
            return "Keep your face in view while recording."
        if not vectors or any(v is None for v in vectors):
            if now - getattr(self, "last_good", -1) > 0.35:
                self.start = None
                self.samples.clear()
            return "Keep one or both hands in view."
        self.last_good = now
        if self.start is None or len(vectors) != self.hand_count:
            self.coords.clear()
            self.hand_count = len(vectors)
            self.start = now
            self.samples.clear()
        if now - self.start < 0.65:
            return f"Hands: {len(vectors)}  /  Get ready..."
        moved = self.coords and np.linalg.norm(positions-self.coords[0], axis=1).max() > 0.36
        if moved or self.samples and any(cg.distance(a,b)[0] > 0.29
                                for a,b in zip(self.samples[0], vectors)):
            self.samples.clear()
            self.start = None
            return "Pose changed. Hold your hands steady."
        if not self.samples or now - self.sample_time >= 0.033:
            self.coords.append(positions)
            self.samples.append(vectors)
            self.sample_time = now
        if len(self.samples) < cg.COUNT:
            return f"Hands: {len(vectors)}  /  {len(self.samples)} of {cg.COUNT} samples"
        name, choice = self.recording
        self.cancel()
        center = np.median(self.samples, axis=0)
        anchor = np.median(self.coords, axis=0)
        choice["positions"] = anchor.round(5).tolist()
        for other, row in self.poses.items():
            if other == name or "positions" not in row or ("partner" in row) != (self.hand_count == 2):
                continue
            if np.linalg.norm(anchor-np.asarray(row["positions"]), axis=1).max() > 0.16:
                continue
            if all(np.median(cg.distance(row[k], v)) < cg.LIMIT
                   for k,v in zip(("samples", "partner"), center)):
                return f"Too similar to {other}. Try a different pose."
        for i, key in enumerate(("samples","partner")[:self.hand_count]):
            choice[key] = np.round([sample[i] for sample in self.samples], 5).tolist()
        if self.commit({**self.poses, name: choice}, name):
            return f"{name} saved."
        return "Could not save gesture."

    def render(self, now, raw, found, face=None):
        self.current = raw
        frame = raw.copy()
        h, w = frame.shape[:2]
        found = sorted(found, key=palm_x)[:2]
        positions = locations(found, face, raw.shape)
        vectors = [cg.features(hand.landmark, w/h) for hand in found]
        pose = None
        if self.recording:
            note = self.collect(vectors, now, positions)
            if not self.recording:
                self.notice = (now + 3, note)
        elif self.mode == "Photo":
            # Only one camera command per frame. Cancellation takes priority.
            commands = [gc.recognize_gesture(hand.landmark) for hand in found]
            order = ("Fist",) if self.photo.deadline else (
                ("Thumbs Up",) if self.photo.photo is not None else ("Peace", "Open Palm"))
            pose = next((cmd for cmd in order if cmd in commands), None)
            self.photo.update(pose, now, raw)
            note = self.photo.status(now)
            if self.photo.photo is not None:
                frame[-h//3:, -w//3:] = cv2.resize(self.photo.photo, (w-w*2//3, h-h*2//3))
        else:
            pose = (self.chosen() if self.pinned else
                    self.trigger.update(found, vectors, now, self.hidden, positions))
            note = "Show a pose with one or both hands."
            if not self.list.names:
                note = "Record a gesture or restore the default filters."
            elif face is None:
                note = "Face the camera."
            elif pose:
                warning = self.trigger.crown.paint(frame, self.images[self.image_key(pose)],
                                                   face, self.size.get(), self.gap.get())
                note = warning or (("Pinned  /  " if self.pinned else "") + pose)
            elif len(found)==2:
                note = "No match. Record both hands as one pose."
            until, message = getattr(self, "notice", (0, ""))
            if now < until and not pose:
                note = message
        if self.output is not None:
            # Photo thumbnails stay local. Filters are already composited here.
            self.output.submit(raw if self.mode == "Photo" else frame)
        self.virtual_btn.config(state="disabled" if self.recording else "normal")
        if self.lines.get() and found:
            import mediapipe as mp
            for hand in found:
                mp.solutions.drawing_utils.draw_landmarks(frame, hand, mp.solutions.hands.HAND_CONNECTIONS)
        self.note.config(text=note.replace("R: retake", "Click Retake"))
        fps = round(1 / max(0.001, now-self.last)) if self.last else 0
        self.last = now
        self.stats.config(text=f"Hands: {len(found)}   /   {fps} FPS")
        if self.output is not None and self.output.ready:
            self.power.config(text="OBS LIVE", fg=GOLD)
        else:
            self.power.config(text="Camera on", fg=MINT)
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
            if self.output is not None:
                if self.output.error:
                    error = self.output.error
                    self.stop_output()
                    messagebox.showerror("Virtual camera", error)
                elif self.output.ready:
                    self.virtual_btn.config(text="Stop virtual cam", bg=PINK, fg=DARK)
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
    if os.name == "nt":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("GestureCam.Desktop")
    window = tk.Tk()
    try:
        Studio(window)
    except Exception as error:
        messagebox.showerror("Could not open GestureCam", str(error))
        window.destroy()
    else:
        window.mainloop()
