import numpy as np


def extract_landmarks(hand_landmarks, frame_width, frame_height):
    """
    Mengambil koordinat x, y, z dari 21 landmark tangan.
    """

    landmarks = []

    for landmark in hand_landmarks.landmark:

        x = landmark.x * frame_width
        y = landmark.y * frame_height
        z = landmark.z * frame_width

        landmarks.append([x, y, z])

    return np.array(landmarks, dtype=np.float32)


def normalize_landmarks(landmarks):
    """
    Normalisasi posisi dan skala landmark tangan.
    """

    # Mengambil titik pergelangan tangan
    wrist = landmarks[0]

    # Normalisasi posisi
    normalized = landmarks - wrist

    # Menghitung jarak pergelangan ke pangkal jari tengah
    scale = np.linalg.norm(normalized[9])

    # Menghindari pembagian dengan nol
    if scale < 1e-6:
        return None

    # Normalisasi skala
    normalized = normalized / scale

    return normalized


def flatten_landmarks(landmarks):
    """
    Mengubah array 21 x 3 menjadi 63 fitur.
    """

    return landmarks.flatten().tolist()