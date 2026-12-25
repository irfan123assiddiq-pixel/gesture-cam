import cv2
import mediapipe as mp
import time


# ==========================================
# INISIALISASI MEDIAPIPE
# ==========================================

mp_holistic = mp.solutions.holistic
mp_draw = mp.solutions.drawing_utils
mp_face_mesh = mp.solutions.face_mesh


# ==========================================
# KONFIGURASI WARNA LANDMARK
# ==========================================

# OpenCV menggunakan format BGR

GREEN = (0, 255, 0)
BLUE = (255, 100, 0)
RED = (0, 0, 255)
YELLOW = (0, 255, 255)
WHITE = (255, 255, 255)
CYAN = (255, 255, 0)


# ==========================================
# FUNGSI MENGGAMBAR LANDMARK
# ==========================================

def draw_landmarks(frame, results):

    # Deteksi tubuh
    if results.pose_landmarks:

        mp_draw.draw_landmarks(
            image=frame,
            landmark_list=results.pose_landmarks,
            connections=mp_holistic.POSE_CONNECTIONS,
            landmark_drawing_spec=mp_draw.DrawingSpec(
                color=GREEN,
                thickness=2,
                circle_radius=3
            ),
            connection_drawing_spec=mp_draw.DrawingSpec(
                color=WHITE,
                thickness=2
            )
        )

    # Deteksi wajah
    if results.face_landmarks:

        mp_draw.draw_landmarks(
            image=frame,
            landmark_list=results.face_landmarks,
            connections=mp_face_mesh.FACEMESH_CONTOURS,
            landmark_drawing_spec=None,
            connection_drawing_spec=mp_draw.DrawingSpec(
                color=CYAN,
                thickness=1
            )
        )

    # Deteksi tangan kiri
    if results.left_hand_landmarks:

        mp_draw.draw_landmarks(
            image=frame,
            landmark_list=results.left_hand_landmarks,
            connections=mp_holistic.HAND_CONNECTIONS,
            landmark_drawing_spec=mp_draw.DrawingSpec(
                color=BLUE,
                thickness=2,
                circle_radius=4
            ),
            connection_drawing_spec=mp_draw.DrawingSpec(
                color=WHITE,
                thickness=2
            )
        )

    # Deteksi tangan kanan
    if results.right_hand_landmarks:

        mp_draw.draw_landmarks(
            image=frame,
            landmark_list=results.right_hand_landmarks,
            connections=mp_holistic.HAND_CONNECTIONS,
            landmark_drawing_spec=mp_draw.DrawingSpec(
                color=RED,
                thickness=2,
                circle_radius=4
            ),
            connection_drawing_spec=mp_draw.DrawingSpec(
                color=WHITE,
                thickness=2
            )
        )


# ==========================================
# FUNGSI MENAMPILKAN INFORMASI
# ==========================================

def draw_information(frame, results, fps):

    face_status = (
        "Detected" if results.face_landmarks else "Not Detected"
    )

    pose_status = (
        "Detected" if results.pose_landmarks else "Not Detected"
    )

    left_status = (
        "Detected" if results.left_hand_landmarks else "Not Detected"
    )

    right_status = (
        "Detected" if results.right_hand_landmarks else "Not Detected"
    )

    # Background informasi
    overlay = frame.copy()

    cv2.rectangle(
        overlay,
        (10, 10),
        (290, 180),
        (20, 20, 20),
        -1
    )

    cv2.addWeighted(
        overlay,
        0.65,
        frame,
        0.35,
        0,
        frame
    )

    information = [
        (f"FPS: {fps:.1f}", GREEN),
        (f"Face: {face_status}", CYAN),
        (f"Body: {pose_status}", GREEN),
        (f"Left Hand: {left_status}", BLUE),
        (f"Right Hand: {right_status}", RED)
    ]

    for index, (text, color) in enumerate(information):

        cv2.putText(
            frame,
            text,
            (20, 38 + index * 31),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            color,
            2,
            cv2.LINE_AA
        )


# ==========================================
# FUNGSI MENAMPILKAN KOORDINAT
# ==========================================

def print_landmark_information(results):

    print("\n" + "=" * 50)
    print("MEDIAPIPE HOLISTIC INFORMATION")
    print("=" * 50)

    if results.face_landmarks:

        face = results.face_landmarks.landmark

        print("Face Landmarks:", len(face))

        nose = face[1]

        print(
            f"Nose Position: "
            f"x={nose.x:.3f}, y={nose.y:.3f}"
        )

    else:
        print("Face: Not Detected")

    if results.pose_landmarks:

        pose = results.pose_landmarks.landmark

        print("Body Landmarks:", len(pose))

        left_shoulder = pose[11]
        right_shoulder = pose[12]

        print(
            f"Left Shoulder: "
            f"x={left_shoulder.x:.3f}, "
            f"y={left_shoulder.y:.3f}"
        )

        print(
            f"Right Shoulder: "
            f"x={right_shoulder.x:.3f}, "
            f"y={right_shoulder.y:.3f}"
        )

    else:
        print("Body: Not Detected")

    if results.left_hand_landmarks:

        left_hand = results.left_hand_landmarks.landmark

        left_wrist = left_hand[0]

        print("Left Hand Landmarks:", len(left_hand))

        print(
            f"Left Wrist: "
            f"x={left_wrist.x:.3f}, "
            f"y={left_wrist.y:.3f}"
        )

    else:
        print("Left Hand: Not Detected")

    if results.right_hand_landmarks:

        right_hand = results.right_hand_landmarks.landmark

        right_wrist = right_hand[0]

        print("Right Hand Landmarks:", len(right_hand))

        print(
            f"Right Wrist: "
            f"x={right_wrist.x:.3f}, "
            f"y={right_wrist.y:.3f}"
        )

    else:
        print("Right Hand: Not Detected")

    # Posisi pergelangan relatif terhadap wajah
    if results.face_landmarks:

        face = results.face_landmarks.landmark

        face_top = min(point.y for point in face)
        face_bottom = max(point.y for point in face)

        face_height = max(face_bottom - face_top, 1e-6)

        for name, hand in [
            ("Left", results.left_hand_landmarks),
            ("Right", results.right_hand_landmarks)
        ]:

            if hand:

                wrist = hand.landmark[0]

                relative_y = (
                    wrist.y - face_top
                ) / face_height

                print(
                    f"{name} Wrist Relative Y: "
                    f"{relative_y:.3f}"
                )

    print("=" * 50)


# ==========================================
# PROGRAM UTAMA
# ==========================================

def main():

    camera = cv2.VideoCapture(0)

    # Resolusi kamera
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
                    print("Gagal membaca kamera")
                    break

                # Konversi BGR ke RGB
                rgb_frame = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2RGB
                )

                # Optimasi pemrosesan
                rgb_frame.flags.writeable = False

                # Proses deteksi holistic
                results = holistic.process(rgb_frame)

                rgb_frame.flags.writeable = True

                # Menggambar landmark
                if show_landmarks:
                    draw_landmarks(frame, results)

                # Membalik preview seperti cermin
                frame = cv2.flip(frame, 1)

                # Menghitung FPS
                current_time = time.perf_counter()

                delta_time = current_time - previous_time

                previous_time = current_time

                current_fps = 1 / max(delta_time, 0.000001)

                if fps == 0:
                    fps = current_fps
                else:
                    fps = (0.9 * fps) + (0.1 * current_fps)

                # Menampilkan informasi
                draw_information(frame, results, fps)

                # Petunjuk kontrol
                cv2.putText(
                    frame,
                    "L: Landmarks | S: Info | Q: Quit",
                    (15, frame.shape[0] - 20),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    WHITE,
                    2,
                    cv2.LINE_AA
                )

                # Menampilkan hasil kamera
                cv2.imshow(
                    "GestureCam - Holistic Tracking",
                    frame
                )

                key = cv2.waitKey(1) & 0xFF

                # Keluar
                if key == ord("q"):
                    break

                # Toggle landmark
                elif key == ord("l"):
                    show_landmarks = not show_landmarks

                # Menampilkan data koordinat
                elif key == ord("s"):
                    print_landmark_information(results)

    finally:

        camera.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()