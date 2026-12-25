"""Record static hand poses in the local user profile."""
import json
import os
from pathlib import Path
import re
import tempfile
import time

import sticker_upload
import cv2
import numpy as np

DATABASE = Path.home() / ".gesture_cam" / "custom_gestures.json"
COUNT = 24
LIMIT = 0.17


def features(points, aspect):
    # Satuan panjang telapak. Pertahankan arah dan sisi tangan.
    p = np.array([(q.x * aspect, q.y, q.z * aspect) for q in points])
    p -= p[0].copy()
    scale = np.linalg.norm(p[9, :2])
    if scale < 0.055 or not np.isfinite(p).all():
        return None
    p /= scale
    p[:, 2] *= 0.35
    # Bobot tambahan pada bentuk masing-masing jari.
    return np.vstack((p[1:], p[[4, 8, 12, 16, 20]] - p[[2, 5, 9, 13, 17]]))


def distance(samples, vector):
    delta = (np.asarray(samples) - vector).reshape(-1, 25, 3)
    errors = np.linalg.norm(delta, axis=2)
    return 0.6 * errors.mean(axis=1) + 0.4 * np.max(errors[:, -5:], axis=1)


def match(poses, vector):
    if vector is None or not poses:
        return None
    scores = sorted((np.sort(distance(row["samples"], vector))[:5].mean(), name)
                    for name, row in poses.items() if "partner" not in row)
    if not scores or scores[0][0] > LIMIT:
        return None
    if len(scores) > 1 and scores[1][0] - scores[0][0] < 0.025:
        return None
    return scores[0][1]


def load(builtins):
    if not DATABASE.exists():
        return {}
    try:
        data = json.loads(DATABASE.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError
        for name, row in data.items():
            samples = np.asarray(row["samples"], dtype=float)
            if "partner" in row:
                partner = np.asarray(row["partner"], dtype=float)
                if partner.shape != (COUNT, 25, 3) or not np.isfinite(partner).all():
                    raise ValueError
            if (name in builtins or row["sticker"] not in builtins
                    or samples.shape != (COUNT, 25, 3) or not np.isfinite(samples).all()):
                raise ValueError
        return data
    except (ValueError, TypeError, KeyError) as error:
        raise ValueError(f"Invalid gesture data. Check {DATABASE}") from error


def save(data):
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=DATABASE.parent, delete=False) as stream:
        temp = Path(stream.name)
    try:
        temp.write_text(json.dumps(data, allow_nan=False), encoding="utf-8")
        os.replace(temp, DATABASE)
    finally:
        temp.unlink(missing_ok=True)


def record():
    import mediapipe as mp
    camera = cv2.VideoCapture(0)
    samples = []
    api = mp.solutions.hands
    try:
        if not camera.isOpened():
            print("Camera unavailable. Close other camera apps.")
            return None
        camera.set(3, 640)
        camera.set(4, 480)
        with api.Hands(max_num_hands=2, model_complexity=0,
                       min_detection_confidence=0.7, min_tracking_confidence=0.7) as hands:
            start = last = None
            while len(samples) < COUNT:
                ok, frame = camera.read()
                if not ok:
                    print("Could not read from the camera.")
                    return None
                frame = cv2.flip(frame, 1)
                found = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)).multi_hand_landmarks or []
                now = time.monotonic()
                vector = None
                if len(found) == 1:
                    hand = found[0]
                    mp.solutions.drawing_utils.draw_landmarks(frame, hand, api.HAND_CONNECTIONS)
                    vector = features(hand.landmark, frame.shape[1] / frame.shape[0])
                if vector is None:
                    start = None
                    samples.clear()
                    label = "Move one hand closer"
                else:
                    if start is None:
                        start = now
                    label = f"Get ready: {max(0, 2 - (now-start)):.1f} s"
                    if now - start >= 2:
                        if samples and distance(samples[0], vector)[0] > LIMIT:
                            samples.clear()
                            start = now
                            label = "Pose changed. Try again..."
                        else:
                            if not samples or now - last >= 0.055:
                                samples.append(vector)
                                last = now
                            label = f"Hold your pose: {len(samples)}/{COUNT}"
                for color, thickness in [((0, 0, 0), 4), ((255, 255, 255), 1)]:
                    cv2.putText(frame, label + " | Q: cancel", (12, 32),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.62, color, thickness)
                cv2.imshow("Record pose", frame)
                if cv2.waitKey(1) & 255 in (27, ord("q"), ord("Q")):
                    return None
            return np.round(samples, 5).tolist()
    finally:
        camera.release()
        cv2.destroyAllWindows()


def main():
    from sticker_overlay import FILES, main as run
    folder = DATABASE.parent / "stickers"
    poses = load(FILES)
    while True:
        print("\n1 Record pose   2 List poses   3 Delete pose   4 Sticker camera   5 Change sticker   Q Quit")
        action = input("Choose: ").strip().lower()
        if action == "q":
            return
        if action == "4":
            run()
            return
        if action in ("2", "3", "5"):
            if not poses:
                print("No saved poses yet.")
                continue
            for name, row in poses.items():
                print(name, "->", row.get("label", FILES[row["sticker"]]))
            if action == "5":
                name = input("Pose name to update: ").strip()
                if name not in poses:
                    print("Pose not found.")
                    continue
                row = poses[name]
                selected = sticker_upload.choose(FILES, folder, row["sticker"])
                if selected:
                    if "partner" in row:
                        selected["partner"] = row["partner"]
                    poses[name] = dict(selected, samples=row["samples"])
                    save(poses)
                    print("Sticker updated for", name)
            if action == "3":
                name = input("Exact name of the pose to delete: ").strip()
                if name in poses and input(f"Delete {name}? [y/N] ").lower() == "y":
                    del poses[name]
                    save(poses)
                    print("Pose deleted.")
        elif action == "1":
            name = input("Pose name: ").strip()
            if (not re.fullmatch(r"[A-Za-z0-9 _-]{1,24}", name)
                    or name.lower() in {n.lower() for n in [*poses, *FILES]}):
                print("Use a unique name with 1-24 letters, numbers, spaces, - or _.")
                continue
            selected = sticker_upload.choose(FILES, folder)
            if not selected:
                continue
            samples = record()
            if samples is None:
                continue
            center = np.median(samples, axis=0)
            if any(np.median(distance(row["samples"], center)) < LIMIT for row in poses.values()):
                print("Too close to a saved pose. Try another.")
                continue
            poses[name] = dict(selected, samples=samples)
            save(poses)
            print(f"{name} saved to {DATABASE}")


if __name__ == "__main__":
    main()
