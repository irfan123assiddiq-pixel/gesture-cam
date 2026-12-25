import cv2
import mediapipe as mp
import time

# Inisialisasi MediaPipe
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

# Konfigurasi deteksi tangan
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    model_complexity=0,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)

# Inisialisasi webcam
camera = cv2.VideoCapture(0)

# Mengatur resolusi kamera
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

# Variabel untuk menghitung FPS
previous_time = time.time()

if not camera.isOpened():
    print("Kamera tidak ditemukan!")
    exit()

while True:
    success, frame = camera.read()

    if not success:
        break

    # Membalik gambar seperti cermin
    frame = cv2.flip(frame, 1)

    # Konversi warna BGR ke RGB
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    # Proses deteksi tangan
    results = hands.process(rgb_frame)

    # Menghitung jumlah tangan
    hand_count = 0

    if results.multi_hand_landmarks:

        hand_count = len(results.multi_hand_landmarks)

        for hand_landmarks in results.multi_hand_landmarks:

            # Menggambar landmark dan kerangka tangan
            mp_draw.draw_landmarks(
                frame,
                hand_landmarks,
                mp_hands.HAND_CONNECTIONS,
                mp_draw.DrawingSpec(
                    color=(0, 255, 0),
                    thickness=2,
                    circle_radius=4
                ),
                mp_draw.DrawingSpec(
                    color=(255, 255, 255),
                    thickness=2
                )
            )

    # Menghitung FPS
    current_time = time.time()

    fps = 1 / max(current_time - previous_time, 0.000001)

    previous_time = current_time

    # Menampilkan FPS
    cv2.putText(
        frame,
        f"FPS: {int(fps)}",
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (0, 255, 0),
        2
    )

    # Menampilkan jumlah tangan
    cv2.putText(
        frame,
        f"Hands: {hand_count}",
        (20, 80),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (0, 255, 255),
        2
    )

    # Menampilkan hasil
    cv2.imshow("GestureCam - Hand Tracking", frame)

    # Tekan Q untuk keluar
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

# Menutup kamera dan MediaPipe
camera.release()
hands.close()
cv2.destroyAllWindows()