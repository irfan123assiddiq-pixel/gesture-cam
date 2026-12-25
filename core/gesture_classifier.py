import numpy as np

from database.gesture_storage import GestureStorage


class GestureClassifier:

    def __init__(
        self,
        threshold=0.75,
        k=5,
        min_margin=0.05
    ):

        self.threshold = threshold

        self.k = k

        self.min_margin = min_margin

        self.storage = GestureStorage()

        # Bobot masing-masing fitur
        self.weights = {
            "shape": 0.30,
            "palm_face": 0.35,
            "palm_body": 0.15,
            "wrist_face": 0.10,
            "elbow": 0.05,
            "hand_distance": 0.05
        }

        # Toleransi jarak setiap fitur
        self.scales = {
            "shape": 0.22,
            "palm_face": 0.40,
            "palm_body": 0.28,
            "wrist_face": 0.40,
            "elbow": 0.40,
            "hand_distance": 0.35
        }

        self.gestures = []

        self.load_gestures()

    # ==========================================
    # MEMUAT DATABASE GESTURE
    # ==========================================

    def load_gestures(self):

        all_gestures = self.storage.get_all_gestures()

        self.gestures = [
            gesture
            for gesture in all_gestures
            if gesture.get("settings", {}).get(
                "enabled", True
            )
            and gesture.get("type") == "static"
            and gesture.get("samples")
        ]

        print("\n" + "=" * 50)
        print("GESTURE CLASSIFIER")
        print("=" * 50)

        print(
            "Total gesture aktif:",
            len(self.gestures)
        )

        for gesture in self.gestures:

            print(
                f"- {gesture['name']} "
                f"({len(gesture['samples'])} samples)"
            )

        print("=" * 50)

    # ==========================================
    # MENGHITUNG KEMIRIPAN FITUR
    # ==========================================

    def calculate_similarity(
        self,
        current,
        reference,
        feature_name
    ):

        if current is None or reference is None:
            return None

        current = np.asarray(
            current,
            dtype=np.float32
        )

        reference = np.asarray(
            reference,
            dtype=np.float32
        )

        if current.shape != reference.shape:
            return None

        if (
            not np.all(np.isfinite(current))
            or not np.all(np.isfinite(reference))
        ):
            return None

        difference = current - reference

        # Bentuk tangan menggunakan RMSE
        if feature_name == "shape":

            distance = np.sqrt(
                np.mean(difference ** 2)
            )

        # Posisi menggunakan Euclidean Distance
        else:

            distance = np.linalg.norm(
                difference.reshape(-1)
            )

        scale = self.scales[feature_name]

        # Konversi jarak menjadi similarity 0-1
        similarity = np.exp(
            -0.5 * (distance / scale) ** 2
        )

        return float(similarity)

    # ==========================================
    # MEMBANDINGKAN FITUR SATU TANGAN
    # ==========================================

    def compare_hand(
        self,
        current_features,
        reference_features,
        side
    ):

        hand_key = f"{side}_hand"

        elbow_key = f"{side}_elbow"

        current_hand = current_features[hand_key]

        reference_hand = reference_features[hand_key]

        if (
            not current_hand["detected"]
            or not reference_hand["detected"]
        ):
            return None

        scores = {}

        # Fitur utama tangan
        feature_names = [
            "shape",
            "palm_face",
            "palm_body",
            "wrist_face"
        ]

        for feature_name in feature_names:

            similarity = self.calculate_similarity(
                current_hand.get(feature_name),
                reference_hand.get(feature_name),
                feature_name
            )

            # Fitur utama wajib tersedia
            if similarity is None:
                return None

            scores[feature_name] = similarity

        # Posisi siku bersifat opsional
        elbow_similarity = self.calculate_similarity(
            current_features.get(elbow_key),
            reference_features.get(elbow_key),
            "elbow"
        )

        if elbow_similarity is not None:

            scores["elbow"] = elbow_similarity

        return scores

    # ==========================================
    # MEMBANDINGKAN SATU SAMPEL GESTURE
    # ==========================================

    def compare_sample(
        self,
        current_features,
        reference_features,
        hand_mode
    ):

        if hand_mode == "right":

            sides = ["right"]

        elif hand_mode == "left":

            sides = ["left"]

        elif hand_mode == "both":

            sides = ["left", "right"]

        else:

            return 0.0

        feature_scores = {}

        for side in sides:

            hand_scores = self.compare_hand(
                current_features,
                reference_features,
                side
            )

            if hand_scores is None:
                return 0.0

            for name, score in hand_scores.items():

                feature_scores.setdefault(
                    name, []
                ).append(score)

        # Khusus gesture dua tangan
        if hand_mode == "both":

            distance_similarity = (
                self.calculate_similarity(
                    current_features.get(
                        "hand_distance"
                    ),
                    reference_features.get(
                        "hand_distance"
                    ),
                    "hand_distance"
                )
            )

            if distance_similarity is not None:

                feature_scores["hand_distance"] = [
                    distance_similarity
                ]

        weighted_score = 0.0

        total_weight = 0.0

        # Menghitung weighted similarity
        for name, scores in feature_scores.items():

            average_score = sum(scores) / len(scores)

            weight = self.weights[name]

            weighted_score += average_score * weight

            total_weight += weight

        if total_weight == 0:

            return 0.0

        return weighted_score / total_weight

    # ==========================================
    # MENGHITUNG SKOR SETIAP GESTURE
    # ==========================================

    def score_gesture(
        self,
        current_features,
        gesture
    ):

        similarities = []

        for sample in gesture["samples"]:

            similarity = self.compare_sample(
                current_features,
                sample,
                gesture["hand_mode"]
            )

            similarities.append(similarity)

        if not similarities:
            return 0.0

        # Urutkan dari similarity tertinggi
        similarities.sort(reverse=True)

        # Ambil K sampel terbaik
        top_k = similarities[:self.k]

        return float(np.mean(top_k))

    # ==========================================
    # PREDIKSI GESTURE
    # ==========================================

    def predict(self, current_features):

        result = {
            "gesture": "Unknown",
            "gesture_id": None,
            "similarity": 0.0,
            "matched": False,
            "scores": {}
        }

        # Memastikan ada tangan terdeteksi
        left_detected = current_features[
            "left_hand"
        ]["detected"]

        right_detected = current_features[
            "right_hand"
        ]["detected"]

        if not left_detected and not right_detected:

            result["gesture"] = "No Hand"

            return result

        if (
            not current_features["face_detected"]
            or not current_features["body_detected"]
        ):

            result["gesture"] = "Tracking Lost"

            return result

        if not self.gestures:

            result["gesture"] = "No Gesture Data"

            return result

        candidates = []

        # Membandingkan seluruh gesture
        for gesture in self.gestures:

            score = self.score_gesture(
                current_features,
                gesture
            )

            result["scores"][gesture["name"]] = score

            candidates.append(
                (score, gesture)
            )

        # Urutkan kandidat terbaik
        candidates.sort(
            key=lambda item: item[0],
            reverse=True
        )

        best_score, best_gesture = candidates[0]

        second_score = (
            candidates[1][0]
            if len(candidates) > 1
            else 0.0
        )

        result["similarity"] = best_score

        # Selisih skor kandidat pertama dan kedua
        margin = best_score - second_score

        # Validasi threshold dan margin
        if (
            best_score >= self.threshold
            and margin >= self.min_margin
        ):

            result["gesture"] = best_gesture["name"]

            result["gesture_id"] = best_gesture["id"]

            result["matched"] = True

        return result