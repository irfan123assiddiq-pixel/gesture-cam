import cv2
import mediapipe as mp

from core.feature_extractor import FeatureExtractor
from core.gesture_recorder import GestureRecorder

from database.gesture_storage import GestureStorage

from .holistic_test import draw_landmarks

# ==========================================
# KONFIGURASI WARNA
# ==========================================

GREEN = (0, 255, 0)
RED = (0, 0, 255)
YELLOW = (0, 255, 255)
WHITE = (255, 255, 255)
CYAN = (255, 255, 0)


# ==========================================
# MENAMPILKAN PROGRESS BAR
# ==========================================

def draw_progress_bar(frame, progress):

    height, width = frame.shape[:2]

    x = 30
    y = height - 95

    bar_width = width - 60
    bar_height = 22

    # Background progress bar
    cv2.rectangle(
        frame,
        (x, y),
        (x + bar_width, y + bar_height),
        (60, 60, 60),
        -1
    )

    # Isi progress bar
    filled_width = int(bar_width * progress)

    if filled_width > 0:

        cv2.rectangle(
            frame,
            (x, y),
            (x + filled_width, y + bar_height),
            GREEN,
            -1
        )

    # Border
    cv2.rectangle(
        frame,
        (x, y),
        (x + bar_width, y + bar_height),
        WHITE,
        1
    )


# ==========================================
# MENAMPILKAN INFORMASI PEREKAMAN
# ==========================================

def draw_recording_info(
    frame,
    recorder,
    gesture_name,
    features
):

    height, width = frame.shape[:2]

    overlay = frame.copy()

    cv2.rectangle(
        overlay,
        (0, 0),
        (width, 110),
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

    # Nama gesture
    cv2.putText(
        frame,
        f"Gesture: {gesture_name}",
        (20, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        CYAN,
        2
    )

    # Mode tangan
    cv2.putText(
        frame,
        f"Hand: {recorder.hand_mode.upper()}",
        (20, 60),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        WHITE,
        2
    )

    # Status perekaman
    if recorder.state == "idle":

        status = "Press R to Record"
        color = WHITE

    elif recorder.state == "countdown":

        status = (
            f"Get Ready: "
            f"{recorder.get_countdown()}"
        )

        color = YELLOW

        # Countdown di tengah layar
        cv2.putText(
            frame,
            str(recorder.get_countdown()),
            (width // 2 - 35, height // 2 + 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            3,
            YELLOW,
            6
        )

    elif recorder.state == "recording":

        if recorder.is_valid_sample(features):

            status = (
                f"Recording: "
                f"{len(recorder.samples)}"
                f"/{recorder.target_samples}"
            )

            color = RED

        else:

            status = "Waiting for face, body and hand"

            color = YELLOW

    elif recorder.state == "completed":

        status = "Completed! Press S to Save"

        color = GREEN

    elif recorder.state == "timeout":

        status = "Timeout! Press R to Retry"

        color = RED

    else:

        status = "Unknown"

        color = WHITE

    cv2.putText(
        frame,
        status,
        (20, 92),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        color,
        2
    )

    # Progress bar
    draw_progress_bar(
        frame,
        recorder.get_progress()
    )

    # Persentase
    percentage = int(
        recorder.get_progress() * 100
    )

    cv2.putText(
        frame,
        f"{percentage}%",
        (30, height - 105),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        GREEN,
        2
    )

    # Kontrol keyboard
    cv2.putText(
        frame,
        "R: Record | S: Save | C: Cancel | Q: Quit",
        (20, height - 25),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        WHITE,
        2
    )


# ==========================================
# PROGRAM UTAMA
# ==========================================

def main():

    storage = GestureStorage()

    extractor = FeatureExtractor()

    # Menampilkan gesture sebelumnya
    storage.show_gestures()

    print("\nCREATE CUSTOM GESTURE")

    gesture_name = input(
        "Masukkan nama gesture: "
    ).strip()

    if not gesture_name:

        print("Nama gesture tidak boleh kosong!")

        return

    print("\nPilih mode tangan:")

    print("1. Tangan kanan")
    print("2. Tangan kiri")
    print("3. Kedua tangan")

    choice = input(
        "Masukkan pilihan (1/2/3): "
    ).strip()

    hand_modes = {
        "1": "right",
        "2": "left",
        "3": "both"
    }

    if choice not in hand_modes:

        print("Pilihan tidak valid!")

        return

    hand_mode = hand_modes[choice]

    # Periksa apakah gesture sudah ada
    existing = storage.get_gesture(gesture_name)

    if existing:

        if existing["hand_mode"] != hand_mode:

            print(
                "Gesture dengan nama ini sudah menggunakan "
                "mode tangan berbeda."
            )

            return

        print(
            f"\nGesture {gesture_name} sudah tersedia."
        )

        print(
            f"Jumlah sampel sebelumnya: "
            f"{existing['sample_count']}"
        )

        print("Sampel baru akan ditambahkan.")

    # Inisialisasi recorder
    recorder = GestureRecorder(
        hand_mode=hand_mode,
        target_samples=30,
        countdown=3,
        sample_interval=0.1
    )

    mp_holistic = mp.solutions.holistic

    camera = cv2.VideoCapture(0)

    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    if not camera.isOpened():

        print("Kamera tidak ditemukan!")

        return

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

                # Deteksi landmark
                results = holistic.process(
                    rgb_frame
                )

                rgb_frame.flags.writeable = True

                # Ekstraksi fitur
                features = extractor.extract(
                    results,
                    frame.shape
                )

                # Update proses perekaman
                recorder.update(features)

                # Visualisasi landmark
                if show_landmarks:

                    draw_landmarks(
                        frame,
                        results
                    )

                # Mirror preview
                frame = cv2.flip(frame, 1)

                # Informasi perekaman
                draw_recording_info(
                    frame,
                    recorder,
                    gesture_name,
                    features
                )

                cv2.imshow(
                    "GestureCam - Custom Gesture Recorder",
                    frame
                )

                key = cv2.waitKey(1) & 0xFF

                # Memulai perekaman
                if key == ord("r"):

                    recorder.start()

                    print("\nPersiapan perekaman...")

                # Menyimpan gesture
                elif key == ord("s"):

                    if recorder.state == "completed":

                        samples = recorder.get_samples()

                        try:

                            gesture = storage.save_gesture(
                                gesture_name,
                                samples,
                                hand_mode
                            )

                        except (OSError, ValueError) as error:

                            print(
                                "Gagal menyimpan gesture:",
                                error
                            )

                            continue

                        print("\n" + "=" * 50)

                        print("GESTURE BERHASIL DISIMPAN")

                        print("Nama:", gesture["name"])

                        print("ID:", gesture["id"])

                        print(
                            "Total sampel:",
                            gesture["sample_count"]
                        )

                        print(
                            "Database:",
                            storage.database_path
                        )

                        print("=" * 50)

                        break

                    else:

                        print(
                            "Perekaman belum selesai!"
                        )

                # Membatalkan perekaman
                elif key == ord("c"):

                    recorder.reset()

                    print("Perekaman dibatalkan.")

                # Toggle landmark
                elif key == ord("l"):

                    show_landmarks = not show_landmarks

                # Keluar
                elif key == ord("q"):

                    break

    finally:

        camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()