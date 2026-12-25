from collections import deque
from collections import Counter


class GestureSmoother:

    def __init__(
        self,
        window_size=7,
        min_votes=5
    ):

        if not 1 <= min_votes <= window_size:
            raise ValueError(
                "min_votes harus antara 1 dan window_size"
            )

        self.window_size = window_size

        self.min_votes = min_votes

        self.history = deque(
            maxlen=window_size
        )

    # ==========================================
    # MENSTABILKAN HASIL PREDIKSI
    # ==========================================

    def update(self, prediction):

        # Hilangkan hasil lama saat tracking hilang
        if prediction["gesture"] in [
            "No Hand",
            "Tracking Lost",
            "No Gesture Data"
        ] and not prediction["matched"]:

            self.reset()

            return {
                "gesture": prediction["gesture"],
                "gesture_id": None,
                "similarity": 0.0,
                "matched": False
            }

        self.history.append(prediction)

        # ID gesture yang berhasil dikenali
        gesture_ids = [
            item["gesture_id"]
            for item in self.history
            if item["matched"]
        ]

        if len(gesture_ids) < self.min_votes:

            return self.unknown_result()

        counter = Counter(gesture_ids)

        best_id, votes = counter.most_common(1)[0]

        if votes < self.min_votes:

            return self.unknown_result()

        # Mengambil prediksi dengan ID yang sama
        matching_results = [
            item
            for item in self.history
            if item["gesture_id"] == best_id
        ]

        # Rata-rata similarity gesture stabil
        average_similarity = sum(
            item["similarity"]
            for item in matching_results
        ) / len(matching_results)

        return {
            "gesture": matching_results[-1]["gesture"],
            "gesture_id": best_id,
            "similarity": average_similarity,
            "matched": True
        }

    # ==========================================
    # HASIL KETIKA BELUM STABIL
    # ==========================================

    def unknown_result(self):

        return {
            "gesture": "Unknown",
            "gesture_id": None,
            "similarity": 0.0,
            "matched": False
        }

    # ==========================================
    # RESET RIWAYAT
    # ==========================================

    def reset(self):

        self.history.clear()