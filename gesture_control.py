"""GestureCam. Jalankan dengan Python 3.11, mediapipe 0.10.21 dan OpenCV."""
import math
import time
from datetime import datetime
from pathlib import Path

PHOTO_DIR = Path(__file__).resolve().parent / "photos"


def recognize_gesture(points):
    # Heuristik untuk tangan tegak menghadap kamera, kiri maupun kanan.
    margin = abs(points[0].y - points[9].y) * 0.12
    if points[0].y <= points[9].y or margin < 0.004:
        return None
    fingers = tuple(points[i].y < points[i - 2].y - margin
                    for i in (8, 12, 16, 20))
    if all(fingers):
        return "Open Palm"
    if fingers == (True, True, False, False):
        return "Peace"
    if not any(fingers):
        if (points[4].y < points[3].y < points[2].y
                and points[4].y < points[5].y - margin):
            return "Thumbs Up"
        return "Fist"
    return None


class CameraControl:
    def __init__(self):
        self.pose = None
        self.since = self.ready_at = 0
        self.fired = False
        self.deadline = None
        self.photo = None
        self.message = ""
        self.message_until = 0

    def update(self, pose, now, frame):
        if pose != self.pose:
            self.pose, self.since, self.fired = pose, now, False

        # Stabilkan pose dan cegah pemicu berulang saat pose ditahan.
        if pose and not self.fired and now - self.since >= 0.4:
            if pose == "Fist":
                self.fired = True
                if self.deadline is not None:
                    self.deadline = None
                    self.notify("Timer dibatalkan", now)
            elif now >= self.ready_at and self.deadline is None:
                self.fired = True
                if self.photo is None:
                    if pose == "Peace":
                        self.deadline = now + 3
                    elif pose == "Open Palm":
                        self.capture(frame, now)
                elif pose == "Thumbs Up":
                    self.save(now)

        if self.deadline is not None and now >= self.deadline:
            self.deadline = None
            self.capture(frame, now)
            self.fired = True

    def notify(self, message, now):
        self.message, self.message_until = message, now + 1.5

    def capture(self, frame, now):
        self.photo = frame.copy()
        self.ready_at = now + 1

    def save(self, now):
        import cv2
        path = PHOTO_DIR / datetime.now().strftime("foto_%Y%m%d_%H%M%S_%f.jpg")
        try:
            PHOTO_DIR.mkdir(exist_ok=True)
            if not cv2.imwrite(str(path), self.photo):
                raise OSError("Gagal menulis foto")
        except (OSError, cv2.error) as exc:
            print(exc)
            self.notify("Gagal menyimpan. Coba lagi.", now)
            return
        self.photo = None
        self.ready_at = now + 1
        self.notify("Foto tersimpan", now)
        print("Foto tersimpan di", path)

    def status(self, now):
        if self.deadline is not None:
            return f"Foto dalam {math.ceil(self.deadline - now)} s | Fist: batal"
        if now < self.message_until:
            return self.message
        if self.photo is not None:
            return "Thumbs Up: simpan | R: ulang"
        return "Open Palm: foto | Peace: timer 3 s"


def main():
    import cv2
    import mediapipe as mp

    control = CameraControl()
    camera = cv2.VideoCapture(0)
    try:
        if not camera.isOpened():
            print("Kamera tidak ditemukan!")
            return
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        mp_hands = mp.solutions.hands
        draw = mp.solutions.drawing_utils
        previous = time.monotonic()
        with mp_hands.Hands(static_image_mode=False, max_num_hands=2,
                            model_complexity=0, min_detection_confidence=0.7,
                            min_tracking_confidence=0.7) as hands:
            while True:
                success, frame = camera.read()
                if not success:
                    print("Gagal membaca kamera.")
                    break
                frame = cv2.flip(frame, 1)
                results = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                detected = results.multi_hand_landmarks or []
                poses = [recognize_gesture(hand.landmark) for hand in detected]
                # Dua tangan tetap ditampilkan. Hanya Fist boleh membatalkan timer.
                pose = poses[0] if len(poses) == 1 else None
                if control.deadline is not None and "Fist" in poses:
                    pose = "Fist"
                now = time.monotonic()
                fps = 1 / max(now - previous, 1e-6)
                previous = now
                # Ambil foto sebelum landmark dan teks digambar.
                control.update(pose, now, frame)
                for hand in detected:
                    draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS,
                                        draw.DrawingSpec((0, 255, 0), 2, 4),
                                        draw.DrawingSpec((255, 255, 255), 2))
                height, width = frame.shape[:2]
                if control.photo is not None:
                    w, h = width // 3, height // 3
                    frame[-h:, -w:] = cv2.resize(control.photo, (w, h))
                label = pose or ("Gunakan satu tangan" if len(poses) > 1 else "-")
                lines = [f"FPS: {int(fps)}   Hands: {len(poses)}   Q: keluar",
                         f"Gesture: {label}", control.status(now)]
                for i, line in enumerate(lines):
                    pos = (12, 28 + i * 29)
                    for color, thickness in [((0, 0, 0), 4), ((0, 255, 255), 1)]:
                        cv2.putText(frame, line, pos, cv2.FONT_HERSHEY_SIMPLEX,
                                    0.65, color, thickness, cv2.LINE_AA)
                cv2.imshow("GestureCam - Gesture Control", frame)
                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    break
                if key == ord("r") and control.photo is not None:
                    control.photo = None
                    control.ready_at = now + 1
                    control.notify("Foto dibuang", now)
    finally:
        camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
