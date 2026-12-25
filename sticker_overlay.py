"""Mode stiker GestureCam. Jalankan dengan python sticker_overlay.py."""
import time
from pathlib import Path

import cv2
import numpy as np

from gesture_control import recognize_gesture
import custom_gesture as custom
import sticker_upload

FOLDER = Path(__file__).resolve().parent / "assets" / "stickers"
FILES = {"Open Palm": "wave.png", "Peace": "peace.png",
         "Fist": "fire.png", "Thumbs Up": "heart.png"}
HOLD = 0.4
DURATION = 3.0
COOLDOWN = 0.7


class Trigger:
    def __init__(self, poses=()):
        self.names = set(FILES).union(poses)
        self.pose = self.active = self.last = None
        self.since = self.end = 0.0
        self.ready = True

    def update(self, pose, now):
        if self.pose != pose:
            self.pose, self.since = pose, now
        stable = now - self.since
        # Abaikan hilangnya deteksi sesaat agar satu pose hanya memicu sekali.
        if pose is None and stable >= 0.25:
            self.last = None
        if now >= self.end:
            self.active = None
        if (pose in self.names and pose != self.last and stable >= HOLD
                and (self.ready or now >= self.end + COOLDOWN)):
            self.active = self.last = pose
            self.end = now + DURATION
            self.ready = False
        return self.active


def load_stickers():
    images = {}
    for pose, filename in FILES.items():
        path = FOLDER / filename
        if not path.is_file():
            raise FileNotFoundError(f"Stiker tidak ditemukan: {path}")
        image = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_UNCHANGED)
        if image is None or image.ndim != 3 or image.shape[2] != 4 or image.dtype != np.uint8:
            raise ValueError(f"Gunakan PNG transparan 8-bit: {path}")
        images[pose] = image
    return images


def prepare(image, size):
    # Kalikan warna dengan alpha sebelum resize agar tepi tetap bersih.
    data = image.astype(np.float32)
    data[:, :, 3] /= 255
    data[:, :, :3] *= data[:, :, 3:]
    h, w = image.shape[:2]
    scale = size / max(h, w)
    return cv2.resize(data, (max(1, round(w * scale)), max(1, round(h * scale))),
                      interpolation=cv2.INTER_AREA)


def overlay(frame, sticker):
    h, w = sticker.shape[:2]
    y = max(0, frame.shape[0] - h - 12)
    x = max(0, frame.shape[1] - w - 12)
    area = frame[y:y+h, x:x+w]
    alpha = sticker[:, :, 3:]
    area[:] = np.clip(sticker[:, :, :3] + area * (1 - alpha), 0, 255).round()


def main():
    import mediapipe as mp

    images = load_stickers()
    poses = custom.load(FILES)
    sticker_upload.add_images(images, poses, custom.DATABASE.parent / "stickers")
    trigger = Trigger(poses)
    size, cached_size = 160, None
    camera = cv2.VideoCapture(0)
    try:
        if not camera.isOpened():
            raise RuntimeError("Kamera tidak tersedia. Tutup aplikasi kamera lain.")
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        api = mp.solutions.hands
        previous = time.monotonic()
        with api.Hands(max_num_hands=2, model_complexity=0,
                       min_detection_confidence=0.7, min_tracking_confidence=0.7) as hands:
            while True:
                ok, frame = camera.read()
                if not ok:
                    print("Gagal membaca webcam.")
                    break
                frame = cv2.flip(frame, 1)
                result = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                found = result.multi_hand_landmarks or []
                pose = None
                if len(found) == 1:
                    points = found[0].landmark
                    vector = custom.features(points, frame.shape[1] / frame.shape[0])
                    pose = custom.match(poses, vector) or recognize_gesture(points)
                now = time.monotonic()
                active = trigger.update(pose, now)
                fps = 1 / max(now - previous, 1e-6)
                previous = now
                for hand in found:
                    mp.solutions.drawing_utils.draw_landmarks(frame, hand, api.HAND_CONNECTIONS)
                side = min(size, *frame.shape[:2])
                if side != cached_size:
                    stickers = {k: prepare(v, side) for k, v in images.items()}
                    cached_size = side
                if active:
                    key_pose = active if active in stickers else poses[active]["sticker"]
                    overlay(frame, stickers[key_pose])
                label = "Gunakan satu tangan" if len(found) > 1 else (pose or "-")
                lines = [f"FPS: {fps:.0f}   Hands: {len(found)}   Gesture: {label}",
                         f"+/- Ukuran: {side}px   Q: keluar"]
                if active:
                    lines.append(f"{active}  {trigger.end - now:.1f} s")
                elif trigger.last and pose == trigger.last:
                    lines.append("Lepaskan pose untuk mengulang")
                for i, line in enumerate(lines):
                    for color, width in [((0, 0, 0), 4), ((255, 255, 255), 1)]:
                        cv2.putText(frame, line, (12, 26 + 26*i), cv2.FONT_HERSHEY_SIMPLEX,
                                    0.6, color, width, cv2.LINE_AA)
                cv2.imshow("GestureCam - Sticker Overlay", frame)
                key = cv2.waitKey(1) & 255
                if key in (27, ord("q"), ord("Q")):
                    break
                if key in (ord("+"), ord("=")):
                    size = min(320, size + 20)
                elif key == ord("-"):
                    size = max(60, size - 20)
    finally:
        camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
