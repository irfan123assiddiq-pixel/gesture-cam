import cv2

# Inisialisasi webcam
camera = cv2.VideoCapture(0)

# Mengatur resolusi kamera
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

# Memeriksa koneksi kamera
if not camera.isOpened():
    print("Kamera tidak ditemukan!")
    exit()

while True:
    success, frame = camera.read()

    if not success:
        break

    # Membalik gambar seperti cermin
    frame = cv2.flip(frame, 1)

    # Menampilkan video
    cv2.imshow("GestureCam - Webcam", frame)

    # Tekan Q untuk keluar
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()