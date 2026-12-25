"""Single-subject tracking for MediaPipe face detections, in camera pixels."""
import math
import cv2
import numpy as np


class HeadTracker:
    def __init__(self):
        self.box = None
        self.seen = None

    def update(self, detections, shape, now):
        h, w = shape[:2]
        boxes = []
        for detection in detections or ():
            rect = detection.location_data.relative_bounding_box
            side = rect.width * w
            if side > 12:
                boxes.append(np.array([(rect.xmin + rect.width/2)*w,
                                       rect.ymin*h, side], dtype=float))
        if self.seen is not None and now - self.seen > 0.5:
            self.box = None
        if boxes:
            if self.box is None:
                self.box = max(boxes, key=lambda b: b[2])
            else:
                # Keep tracking the same subject when another face enters.
                candidate = min(boxes, key=lambda b: np.linalg.norm(b-self.box))
                delta = np.linalg.norm(candidate[:2]-self.box[:2]) / self.box[2]
                if delta > 1.45:
                    self.box = candidate.copy()
                dt = max(0.001, now-self.seen)
                alpha = 1 - math.exp(-dt*(12 + min(30, delta*85)))
                self.box += (candidate-self.box) * [alpha, alpha, 1-math.exp(-dt*9)]
            self.seen = now
        return None if self.box is None else tuple(self.box)


class Crown:
    def __init__(self):
        self.source = None
        self.pixels = None

    def paint(self, frame, image, face, percent, gap):
        if face is None:
            return "Hadapkan wajah ke kamera."
        cx, top, width = face
        h, w = frame.shape[:2]
        # The detector outlines the face, not the top of the hair.
        bottom = min(h, round(max(top - width * gap / 100, min(top, width * 0.4))))
        if bottom < 22:
            return "Mundur sedikit agar ada ruang di atas kepala."
        if self.source is not image:
            self.source = image
            self.pixels = image.astype(np.float32)
            self.pixels[:, :, 3] /= 255
            self.pixels[:, :, :3] *= self.pixels[:, :, 3:]
        ih, iw = image.shape[:2]
        scale = min(width*percent/100/max(ih, iw), w/iw, (bottom-3)/ih)
        sw, sh = max(1, round(iw*scale)), max(1, round(ih*scale))
        x = max(0, min(w-sw, round(cx-sw/2)))
        y = bottom-sh
        tile = cv2.resize(self.pixels, (sw, sh), interpolation=cv2.INTER_LINEAR)
        area = frame[y:bottom, x:x+sw]
        area[:] = np.clip(tile[:, :, :3] + area*(1-tile[:, :, 3:]), 0, 255).round()
        return ""
