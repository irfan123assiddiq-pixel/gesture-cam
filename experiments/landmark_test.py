import cv2
import mediapipe as mp
import time

from utils.landmark_utils import (
    extract_landmarks,
    normalize_landmarks,
    flatten_landmarks
)

# Inisialisasi MediaPipe
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    model_complexity=0,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)

# Inisialisasi webcam
camera = cv2.VideoCapture(0)

camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

if not camera.isOpened():
    hands.close()
    raise RuntimeError("Kamera tidak ditemukan!")

previous_time = time.perf_counter()

try:
    while True:

        success, frame = camera.read()

        if not success:
            break

        frame = cv2.flip(frame, 1)

        height, width, _ = frame.shape

        # Konversi BGR ke RGB
        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        results = hands.process(rgb_frame)

        features = None
        normalized = None

        if results.multi_hand_landmarks:

            hand_landmarks = results.multi_hand_landmarks[0]

            # Menggambar kerangka tangan
            mp_draw.draw_landmarks(
                frame,
                hand_landmarks,
                mp_hands.HAND_CONNECTIONS
            )

            # Ekstraksi landmark
            landmarks = extract_landmarks(
                hand_landmarks,
                width,
                height
            )

            # Normalisasi landmark
            normalized = normalize_landmarks(landmarks)

            if normalized is not None:

                # Mengubah menjadi 63 fitur
                features = flatten_landmarks(normalized)

                # Menampilkan ID setiap landmark
                for index, point in enumerate(landmarks):

                    x = int(point[0])
                    y = int(point[1])

                    cv2.putText(
                        frame,
                        str(index),
                        (x + 5, y - 5),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.4,
                        (0, 255, 255),
                        1
                    )

        # Menghitung FPS
        current_time = time.perf_counter()

        fps = 1 / max(
            current_time - previous_time,
            0.000001
        )

        previous_time = current_time

        # Status deteksi
        status = "Detected" if features else "Not Detected"

        feature_count = len(features) if features else 0

        # Menampilkan FPS
        cv2.putText(
            frame,
            f"FPS: {int(fps)}",
            (20, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        # Menampilkan status tangan
        cv2.putText(
            frame,
            f"Hand: {status}",
            (20, 70),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 255),
            2
        )

        # Menampilkan jumlah fitur
        cv2.putText(
            frame,
            f"Features: {feature_count}",
            (20, 105),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 200, 0),
            2
        )

        # Informasi kontrol
        cv2.putText(
            frame,
            "S: Show Features | Q: Quit",
            (20, height - 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )

        cv2.imshow(
            "GestureCam - Landmark Extraction",
            frame
        )

        key = cv2.waitKey(1) & 0xFF

        # Menampilkan hasil ekstraksi ke terminal
        if key == ord("s"):

            if features is not None:

                print("\n" + "=" * 50)
                print("LANDMARK EXTRACTION")
                print("=" * 50)

                print("Jumlah landmark:", len(landmarks))
                print("Shape:", landmarks.shape)
                print("Jumlah fitur:", len(features))

                print("\nNormalized Landmarks:")
                print(normalized.round(4))

                print("\nFeature Vector:")
                print([round(x, 4) for x in features])

                print("=" * 50)

            else:
                print("Tangan belum terdeteksi!")

        # Keluar dari program
        elif key == ord("q"):
            break

finally:
    camera.release()
    hands.close()
    cv2.destroyAllWindows()