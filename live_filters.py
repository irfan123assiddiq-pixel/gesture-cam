"""Immediate recognition, with short dropout tolerance per hand."""
import numpy as np
import gesture_control as gc
from head_filter import Crown


def normalized(vector):
    # Align wrist -> middle MCP to vertical for tilted hands and old samples.
    v = np.array(vector, dtype=float, copy=True)
    x, y = v[..., 8, 0:1], v[..., 8, 1:2]
    den = np.maximum(1e-6, np.hypot(x, y))
    a, b = -y / den, x / den
    v[..., 0], v[..., 1] = a*v[..., 0] + b*v[..., 1], -b*v[..., 0] + a*v[..., 1]
    return v


# Distances are measured in units of palm length, not confidence percentages.
LEVELS = {"Ketat": 0, "Sedang": 46, "Longgar": 80}


def score(samples, vector):
    # Compare overall shape and finger directions. Reduce the weight of noisy
    # depth and sideways finger spread while keeping a strong curl mismatch.
    diff = (samples - vector) * [0.79, 1.0, 0.62]
    errors = np.sqrt(np.sum(diff * diff, axis=-1))
    fingers = errors[:, -5:]
    curl = np.abs(diff[:, -5:, 1])
    distance = (0.38 * errors[:, :20].mean(axis=1)
                + 0.25 * fingers.mean(axis=1)
                + 0.16 * fingers.max(axis=1)
                + 0.21 * curl.max(axis=1))
    # A fully folded finger in place of an extended one changes the gesture.
    distance = np.maximum(distance, 0.49 * curl.max(axis=1))
    return np.partition(distance, 4)[:5].mean()


def nearest(scores, limit, previous=None):
    if not scores:
        return None
    best, name = min(scores)
    # Prefer a stable result only on near ties. Never wait for a timer.
    if previous:
        old = next((v for v, n in scores if n == previous), float("inf"))
        if old <= limit + 0.045 and old <= best + 0.025 and (best > 0.04 or name == previous):
            return previous
    return name if best <= limit else None


def builtin(points, vector):
    raw = gc.recognize_gesture(points)
    if vector is None or raw == "Thumbs Up":
        return raw
    # Determine extension along the palm, even when a hand is tilted.
    v = normalized(vector)
    fingers = tuple(v[i-1, 1] < v[i-3, 1] - 0.12 for i in (8,12,16,20))
    if all(fingers):
        return "Open Palm"
    if fingers == (True, True, False, False):
        return "Peace"
    if not any(fingers):
        return "Fist"
    return raw


def palm_x(hand):
    return sum(hand.landmark[i].x for i in (0,5,9,13,17))/5


def locations(hands, face, shape):
    """Palm centers, relative to the middle of the face in face-width units."""
    if not face or not hands or face[2] < 1:
        return None
    x, top, width = face
    h, w = shape[:2]
    return np.array([[(palm_x(hand)*w-x)/width,
                      (sum(hand.landmark[i].y for i in (0,5,9,13,17))*h/5-top)/width-0.5]
                     for hand in hands])


class Live:
    def __init__(self, poses, tolerance=80):
        self.set_level(tolerance)
        self.templates = {}
        for name, row in poses.items():
            samples = [normalized(row["samples"])]
            if "partner" in row:
                samples.append(normalized(row["partner"]))
            anchors = np.asarray(row.get("positions", []), dtype=float)
            if anchors.shape != (len(samples), 2) or not np.isfinite(anchors).all():
                anchors = None
            self.templates[name] = (samples, anchors)
        self.active = None
        self.seen = -100
        self.crown = Crown()

    def set_level(self, percent):
        level = max(0, min(100, int(percent))) / 100
        self.limit = 0.14 + 0.20625 * level
        self.radius = 0.18 + 0.47 * level

    def match(self, vectors, positions):
        aligned = [normalized(v) for v in vectors]
        results, legacy = [], []
        for name, (samples, anchors) in self.templates.items():
            if len(samples) != len(aligned):
                continue
            distance = 0
            if anchors is not None:
                if positions is None:
                    continue
                distance = np.linalg.norm(positions-anchors, axis=1).max()/self.radius
                if distance > 1.0:
                    continue
            shape = max(min(score(template, v), score(template, v*[-1,1,1])+0.015)
                        for template,v in zip(samples, aligned))
            if anchors is None:
                legacy.append((shape, name))
            elif shape <= self.limit * 1.18:
                results.append((0.67*distance + 0.33*shape/(self.limit*1.18), name))
        if results:
            return nearest(results, 1.0, self.active)
        return nearest(legacy, self.limit, self.active)

    def update(self, hands, vectors, now, hidden, positions=None):
        # A single decision for the complete pose. Never split a pair.
        label = None
        if hands and all(v is not None for v in vectors):
            label = self.match(vectors, positions)
        if not label and len(hands)==1:
            label = builtin(hands[0].landmark, vectors[0])
        if label in hidden:
            label = None
        if label:
            self.active, self.seen = label, now
        elif now-self.seen > 0.28:
            self.active = None
        return self.active
