import cv2
import mediapipe as mp
import time
import json

from core.feature_extractor import FeatureExtractor
from .holistic_test import draw_landmarks


# ==========================================
# INISIALISASI
# ==========================================

mp_holistic = mp.solutions.holistic

extractor = FeatureExtractor()


# ==========================================
# FORMAT KOORDINAT
# ==========================================

def format_position(position):

    if position is None:
        return "N/A"

    return f"({position[0]:.2f}, {position[1]:.2f})"


# ==========================================
# MENAMPILKAN INFORMASI FITUR
# ==========================================

def draw_features(frame, features, fps):

    left = features["left_hand"]
    right = features["right_hand"]

    information = [
        f"FPS: {fps:.1f}",

        f"Face: {features['face_detected']}",

        f"Body: {features['body_detected']}",

        f"L Face: {format_position(left['palm_face'])}",

        f"R Face: {format_position(right['palm_face'])}",

        f"L Body: {format_position(left['palm_body'])}",

        f"R Body: {format_position(right['palm_body'])}"
    ]

    overlay = frame.copy()

    cv2.rectangle(
        overlay,
        (10, 10),
        (270, 225),
        (20, 20, 20),
        -1
    )

    cv2.addWeighted(
        overlay,
        0.7,
        frame,
        0.3,
        0,
        frame
    )

    for index, text in enumerate(information):

        cv2.putText(
            frame,
            text,
            (20, 35 + index * 29),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.52,
            (0, 255, 0),
            1,
            cv2.LINE_AA
        )


# ==========================================
# MENAMPILKAN HASIL KE TERMINAL
# ==========================================

def print_features(features):

    print("\n" + "=" * 55)
    print("GESTURECAM FEATURE EXTRACTION")
    print("=" * 55)

    print(
        "Face Detected:",
        features["face_detected"]
    )

    print(
        "Body Detected:",
        features["body_detected"]
    )

    for side in ["left_hand", "right_hand"]:

        hand = features[side]

        print("\n", side.upper())

        print("Detected:", hand["detected"])

        print(
            "Palm Relative to Face:",
            format_position(hand["palm_face"])
        )

        print(
            "Palm Relative to Body:",
            format_position(hand["palm_body"])
        )

        print(
            "Wrist Relative to Face:",
            format_position(hand["wrist_face"])
        )

        if hand["shape"] is not None:

            print(
                "Hand Shape Features:",
                len(hand["shape"])
            )

    print("\nBODY FEATURES")

    print(
        "Left Elbow:",
        format_position(features["left_elbow"])
    )

    print(
        "Right Elbow:",
        format_position(features["right_elbow"])
    )

    print(
        "Hand Distance:",
        features["hand_distance"]
    )

    print("=" * 55)


# ==========================================
# PROGRAM UTAMA
# ==========================================

def main():

    camera = cv2.VideoCapture(0)

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    if not camera.isOpened():
        print("Kamera tidak ditemukan!")
        return

    previous_time = time.perf_counter()

    fps = 0

    show_landmarks = True

    try:

        with mp_holistic.Holistic(
            static_image_mode=False,
            model_complexity=1,
            smooth_landmarks=True,
            enable_segmentation=False,
            refine_face_landmarks=False,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        ) as holistic:

            while True:

                success, frame = camera.read()

                if not success:
                    break

                # Konversi warna
                rgb_frame = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2RGB
                )

                rgb_frame.flags.writeable = False

                # Deteksi MediaPipe
                results = holistic.process(rgb_frame)

                rgb_frame.flags.writeable = True

                # Ekstraksi fitur
                features = extractor.extract(
                    results,
                    frame.shape
                )

                # Visualisasi landmark
                if show_landmarks:

                    draw_landmarks(
                        frame,
                        results
                    )

                # Mirror preview
                frame = cv2.flip(frame, 1)

                # Menghitung FPS
                current_time = time.perf_counter()

                delta_time = current_time - previous_time

                previous_time = current_time

                current_fps = 1 / max(
                    delta_time,
                    0.000001
                )

                if fps == 0:
                    fps = current_fps

                else:
                    fps = (
                        0.9 * fps
                        + 0.1 * current_fps
                    )

                # Menampilkan fitur
                draw_features(
                    frame,
                    features,
                    fps
                )

                # Kontrol keyboard
                cv2.putText(
                    frame,
                    "S: Info | J: JSON | L: Landmarks | Q: Quit",
                    (15, frame.shape[0] - 20),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.48,
                    (255, 255, 255),
                    2,
                    cv2.LINE_AA
                )

                cv2.imshow(
                    "GestureCam - Feature Extraction",
                    frame
                )

                key = cv2.waitKey(1) & 0xFF

                if key == ord("q"):
                    break

                elif key == ord("l"):
                    show_landmarks = not show_landmarks

                elif key == ord("s"):
                    print_features(features)

                elif key == ord("j"):

                    print(
                        json.dumps(
                            features,
                            indent=4
                        )
                    )

    finally:

        camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()