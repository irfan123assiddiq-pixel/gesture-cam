import cv2
import mediapipe as mp
import time

from core.feature_extractor import FeatureExtractor
from core.gesture_classifier import GestureClassifier
from core.gesture_smoother import GestureSmoother

from .holistic_test import draw_landmarks


# ==========================================
# KONFIGURASI WARNA
# ==========================================

GREEN = (0, 255, 0)
RED = (0, 0, 255)
YELLOW = (0, 255, 255)
WHITE = (255, 255, 255)
CYAN = (255, 255, 0)
GRAY = (150, 150, 150)


# ==========================================
# MENAMPILKAN INFORMASI PREDIKSI
# ==========================================

def draw_prediction(
    frame,
    prediction,
    raw_prediction,
    fps,
    show_scores
):

    height, width = frame.shape[:2]

    gesture = prediction["gesture"]

    similarity = prediction["similarity"]

    matched = prediction["matched"]

    if matched:

        color = GREEN
        status = "MATCHED"

    else:

        color = YELLOW
        status = "NOT MATCHED"

    # Background panel informasi
    overlay = frame.copy()

    cv2.rectangle(
        overlay,
        (10, 10),
        (330, 155),
        (20, 20, 20),
        -1
    )

    cv2.addWeighted(
        overlay,
        0.75,
        frame,
        0.25,
        0,
        frame
    )

    # FPS
    cv2.putText(
        frame,
        f"FPS: {fps:.1f}",
        (20, 38),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        WHITE,
        2
    )

    # Nama gesture
    cv2.putText(
        frame,
        f"Gesture: {gesture}",
        (20, 72),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        color,
        2
    )

    # Similarity
    cv2.putText(
        frame,
        f"Similarity: {similarity * 100:.1f}%",
        (20, 105),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        CYAN,
        2
    )

    # Status
    cv2.putText(
        frame,
        f"Status: {status}",
        (20, 137),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        color,
        2
    )

    # Menampilkan skor seluruh gesture
    if show_scores and raw_prediction["scores"]:

        scores = raw_prediction["scores"]

        sorted_scores = sorted(
            scores.items(),
            key=lambda item: item[1],
            reverse=True
        )

        panel_x = width - 225

        panel_height = 45 + (
            min(len(sorted_scores), 5) * 42
        )

        overlay = frame.copy()

        cv2.rectangle(
            overlay,
            (panel_x, 10),
            (width - 10, panel_height),
            (20, 20, 20),
            -1
        )

        cv2.addWeighted(
            overlay,
            0.75,
            frame,
            0.25,
            0,
            frame
        )

        cv2.putText(
            frame,
            "RAW SCORES",
            (panel_x + 10, 34),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            WHITE,
            2
        )

        for index, (name, score) in enumerate(
            sorted_scores[:5]
        ):

            y = 60 + index * 42

            bar_width = 190

            filled_width = int(
                bar_width * score
            )

            if matched and name == gesture:

                bar_color = GREEN

            else:

                bar_color = CYAN

            cv2.putText(
                frame,
                f"{name[:14]}: {score * 100:.1f}%",
                (panel_x + 10, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                WHITE,
                1,
                cv2.LINE_AA
            )

            # Background progress bar
            cv2.rectangle(
                frame,
                (panel_x + 10, y + 6),
                (panel_x + 10 + bar_width, y + 14),
                (75, 75, 75),
                -1
            )

            # Isi progress bar
            if filled_width > 0:

                cv2.rectangle(
                    frame,
                    (panel_x + 10, y + 6),
                    (
                        panel_x + 10 + filled_width,
                        y + 14
                    ),
                    bar_color,
                    -1
                )

    # Petunjuk keyboard
    cv2.putText(
        frame,
        "L: Landmarks | D: Scores | R: Reload | Q: Quit",
        (15, height - 20),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.47,
        WHITE,
        2,
        cv2.LINE_AA
    )


# ==========================================
# PROGRAM UTAMA
# ==========================================

def main():

    # Inisialisasi modul
    extractor = FeatureExtractor()

    classifier = GestureClassifier(
        threshold=0.75,
        k=5,
        min_margin=0.05
    )

    smoother = GestureSmoother(
        window_size=7,
        min_votes=5
    )

    if not classifier.gestures:

        print("Belum ada gesture yang tersimpan.")

        return

    # Inisialisasi MediaPipe
    mp_holistic = mp.solutions.holistic

    # Inisialisasi kamera
    camera = cv2.VideoCapture(0)

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    if not camera.isOpened():

        print("Kamera tidak ditemukan!")

        return

    previous_time = time.perf_counter()

    fps = 0

    show_landmarks = True

    show_scores = True

    previous_gesture = None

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

                    print("Gagal membaca kamera")

                    break

                # Konversi BGR ke RGB
                rgb_frame = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2RGB
                )

                rgb_frame.flags.writeable = False

                # Deteksi wajah, tubuh dan tangan
                results = holistic.process(
                    rgb_frame
                )

                rgb_frame.flags.writeable = True

                # Ekstraksi fitur
                features = extractor.extract(
                    results,
                    frame.shape
                )

                # Klasifikasi gesture
                raw_prediction = classifier.predict(
                    features
                )

                # Menstabilkan hasil prediksi
                prediction = smoother.update(
                    raw_prediction
                )

                # Menampilkan informasi jika gesture berubah
                current_gesture = prediction["gesture"]

                if current_gesture != previous_gesture:

                    print(
                        f"Gesture: {current_gesture} | "
                        f"Similarity: "
                        f"{prediction['similarity']:.3f}"
                    )

                    previous_gesture = current_gesture

                # Menggambar landmark
                if show_landmarks:

                    draw_landmarks(
                        frame,
                        results
                    )

                # Mirror preview
                frame = cv2.flip(frame, 1)

                # Menghitung FPS
                current_time = time.perf_counter()

                delta_time = (
                    current_time - previous_time
                )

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

                # Menampilkan hasil prediksi
                draw_prediction(
                    frame,
                    prediction,
                    raw_prediction,
                    fps,
                    show_scores
                )

                cv2.imshow(
                    "GestureCam - Real-Time Recognition",
                    frame
                )

                key = cv2.waitKey(1) & 0xFF

                # Keluar
                if key == ord("q"):

                    break

                # Toggle landmark
                elif key == ord("l"):

                    show_landmarks = (
                        not show_landmarks
                    )

                # Toggle similarity scores
                elif key == ord("d"):

                    show_scores = not show_scores

                # Reload database gesture
                elif key == ord("r"):

                    classifier.load_gestures()

                    smoother.reset()

                    previous_gesture = None

                    print("Database berhasil dimuat ulang")

                # Detail hasil prediksi
                elif key == ord("s"):

                    print("\n" + "=" * 50)

                    print("GESTURE RECOGNITION RESULTS")

                    print("=" * 50)

                    print(
                        "Raw Prediction:",
                        raw_prediction["gesture"]
                    )

                    print(
                        "Stable Prediction:",
                        prediction["gesture"]
                    )

                    print(
                        "Similarity:",
                        round(
                            prediction["similarity"],
                            4
                        )
                    )

                    print("\nALL GESTURE SCORES")

                    for name, score in (
                        raw_prediction["scores"].items()
                    ):

                        print(
                            f"{name}: {score:.4f}"
                        )

                    print("=" * 50)

    finally:

        camera.release()

        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()