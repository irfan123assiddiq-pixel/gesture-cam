import numpy as np


class FeatureExtractor:

    def __init__(self):

        self.epsilon = 1e-6
        self.visibility_threshold = 0.5

    # ==========================================
    # KONVERSI LANDMARK KE NUMPY ARRAY
    # ==========================================

    def get_points(self, landmarks, width, height):

        return np.array([
            [
                point.x * width,
                point.y * height
            ]
            for point in landmarks.landmark
        ], dtype=np.float32)

    # ==========================================
    # EKSTRAKSI INFORMASI WAJAH
    # ==========================================

    def extract_face(self, face_landmarks, width, height):

        if face_landmarks is None:
            return None

        points = self.get_points(
            face_landmarks,
            width,
            height
        )

        x_min = np.min(points[:, 0])
        x_max = np.max(points[:, 0])

        y_min = np.min(points[:, 1])
        y_max = np.max(points[:, 1])

        face_width = x_max - x_min
        face_height = y_max - y_min

        if face_width < 10 or face_height < 10:
            return None

        face_center = np.array([
            (x_min + x_max) / 2,
            (y_min + y_max) / 2
        ])

        return {
            "center": face_center,
            "width": float(face_width),
            "height": float(face_height)
        }

    # ==========================================
    # EKSTRAKSI INFORMASI TUBUH
    # ==========================================

    def extract_body(self, pose_landmarks, width, height):

        if pose_landmarks is None:
            return None

        pose = pose_landmarks.landmark

        # Memastikan kedua bahu terlihat
        if (
            pose[11].visibility < self.visibility_threshold
            or pose[12].visibility < self.visibility_threshold
        ):
            return None

        points = self.get_points(
            pose_landmarks,
            width,
            height
        )

        left_shoulder = points[11]
        right_shoulder = points[12]

        shoulder_center = (
            left_shoulder + right_shoulder
        ) / 2

        shoulder_width = np.linalg.norm(
            left_shoulder - right_shoulder
        )

        if shoulder_width < 20:
            return None

        return {
            "center": shoulder_center,
            "width": float(shoulder_width)
        }

    # ==========================================
    # NORMALISASI BENTUK TANGAN
    # ==========================================

    def extract_hand_shape(
        self,
        hand_landmarks,
        width,
        height
    ):

        points = np.array([
            [
                point.x * width,
                point.y * height,
                point.z * width
            ]
            for point in hand_landmarks.landmark
        ], dtype=np.float32)

        # Normalisasi posisi terhadap pergelangan
        normalized = points - points[0]

        # Normalisasi ukuran telapak tangan
        palm_size = np.linalg.norm(normalized[9])

        if palm_size < self.epsilon:
            return None

        normalized = normalized / palm_size

        return normalized.flatten().tolist()

    # ==========================================
    # POSISI PUSAT TELAPAK TANGAN
    # ==========================================

    def get_palm_center(
        self,
        hand_landmarks,
        width,
        height
    ):

        points = self.get_points(
            hand_landmarks,
            width,
            height
        )

        # Wrist dan pangkal empat jari
        palm_indices = [0, 5, 9, 13, 17]

        palm_center = np.mean(
            points[palm_indices],
            axis=0
        )

        return palm_center

    # ==========================================
    # NORMALISASI TERHADAP WAJAH
    # ==========================================

    def relative_to_face(self, point, face):

        if face is None:
            return None

        relative_x = (
            point[0] - face["center"][0]
        ) / face["width"]

        relative_y = (
            point[1] - face["center"][1]
        ) / face["height"]

        return [
            float(relative_x),
            float(relative_y)
        ]

    # ==========================================
    # NORMALISASI TERHADAP TUBUH
    # ==========================================

    def relative_to_body(self, point, body):

        if body is None:
            return None

        relative = (
            point - body["center"]
        ) / body["width"]

        return relative.tolist()

    # ==========================================
    # EKSTRAKSI FITUR TANGAN
    # ==========================================

    def extract_hand(
        self,
        hand_landmarks,
        face,
        body,
        width,
        height
    ):

        if hand_landmarks is None:

            return {
                "detected": False,
                "shape": None,
                "palm_face": None,
                "palm_body": None,
                "wrist_face": None
            }

        points = self.get_points(
            hand_landmarks,
            width,
            height
        )

        wrist = points[0]

        palm_center = self.get_palm_center(
            hand_landmarks,
            width,
            height
        )

        hand_shape = self.extract_hand_shape(
            hand_landmarks,
            width,
            height
        )

        return {
            "detected": True,

            "shape": hand_shape,

            "palm_face": self.relative_to_face(
                palm_center,
                face
            ),

            "palm_body": self.relative_to_body(
                palm_center,
                body
            ),

            "wrist_face": self.relative_to_face(
                wrist,
                face
            )
        }

    # ==========================================
    # EKSTRAKSI POSISI SIKU
    # ==========================================

    def extract_elbow(
        self,
        pose_landmarks,
        index,
        body,
        width,
        height
    ):

        if pose_landmarks is None or body is None:
            return None

        elbow = pose_landmarks.landmark[index]

        if elbow.visibility < self.visibility_threshold:
            return None

        point = np.array([
            elbow.x * width,
            elbow.y * height
        ])

        return self.relative_to_body(point, body)

    # ==========================================
    # EKSTRAKSI SELURUH FITUR
    # ==========================================

    def extract(self, results, frame_shape):

        height, width = frame_shape[:2]

        # Informasi wajah
        face = self.extract_face(
            results.face_landmarks,
            width,
            height
        )

        # Informasi tubuh
        body = self.extract_body(
            results.pose_landmarks,
            width,
            height
        )

        # Tangan kiri
        left_hand = self.extract_hand(
            results.left_hand_landmarks,
            face,
            body,
            width,
            height
        )

        # Tangan kanan
        right_hand = self.extract_hand(
            results.right_hand_landmarks,
            face,
            body,
            width,
            height
        )

        # Siku kiri
        left_elbow = self.extract_elbow(
            results.pose_landmarks,
            13,
            body,
            width,
            height
        )

        # Siku kanan
        right_elbow = self.extract_elbow(
            results.pose_landmarks,
            14,
            body,
            width,
            height
        )

        # Jarak kedua telapak tangan
        hand_distance = None

        if (
            left_hand["palm_body"] is not None
            and right_hand["palm_body"] is not None
        ):

            left_position = np.array(
                left_hand["palm_body"]
            )

            right_position = np.array(
                right_hand["palm_body"]
            )

            hand_distance = float(
                np.linalg.norm(
                    left_position - right_position
                )
            )

        return {
            "face_detected": face is not None,
            "body_detected": body is not None,
            "left_hand": left_hand,
            "right_hand": right_hand,
            "left_elbow": left_elbow,
            "right_elbow": right_elbow,
            "hand_distance": hand_distance
        }