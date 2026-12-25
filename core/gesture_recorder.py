import time
import copy


class GestureRecorder:

    def __init__(
        self,
        hand_mode="right",
        target_samples=30,
        countdown=3,
        sample_interval=0.1
    ):

        self.hand_mode = hand_mode

        self.target_samples = target_samples

        self.countdown = countdown

        self.sample_interval = sample_interval

        self.samples = []

        self.state = "idle"

        self.start_time = 0

        self.last_sample_time = 0

        self.timeout = 15

    # ==========================================
    # MEMULAI PEREKAMAN
    # ==========================================

    def start(self):

        self.samples = []

        self.state = "countdown"

        self.start_time = time.monotonic()

        self.last_sample_time = 0

    # ==========================================
    # RESET PEREKAMAN
    # ==========================================

    def reset(self):

        self.samples = []

        self.state = "idle"

        self.start_time = 0

        self.last_sample_time = 0

    # ==========================================
    # VALIDASI SAMPEL
    # ==========================================

    def is_valid_sample(self, features):

        # Wajah harus terdeteksi
        if not features["face_detected"]:
            return False

        # Tubuh harus terdeteksi
        if not features["body_detected"]:
            return False

        left = features["left_hand"]
        right = features["right_hand"]

        def valid_hand(hand):

            return (
                hand["detected"]
                and hand["shape"] is not None
                and hand["palm_face"] is not None
                and hand["palm_body"] is not None
                and hand["wrist_face"] is not None
            )

        if self.hand_mode == "left":

            return valid_hand(left)

        if self.hand_mode == "right":

            return valid_hand(right)

        if self.hand_mode == "both":

            return (
                valid_hand(left)
                and valid_hand(right)
            )

        return False

    # ==========================================
    # PROSES PEREKAMAN
    # ==========================================

    def update(self, features):

        current_time = time.monotonic()

        # Proses countdown
        if self.state == "countdown":

            elapsed = current_time - self.start_time

            if elapsed >= self.countdown:

                self.state = "recording"

                self.start_time = current_time

        # Proses pengambilan sampel
        if self.state == "recording":

            elapsed = current_time - self.start_time

            # Timeout jika terlalu lama
            if elapsed >= self.timeout:

                self.state = "timeout"

                return

            # Memastikan data valid
            if not self.is_valid_sample(features):

                return

            # Mengatur interval pengambilan sampel
            if (
                current_time - self.last_sample_time
                >= self.sample_interval
            ):

                self.samples.append(
                    copy.deepcopy(features)
                )

                self.last_sample_time = current_time

            # Perekaman selesai
            if len(self.samples) >= self.target_samples:

                self.state = "completed"

    # ==========================================
    # MENGHITUNG COUNTDOWN
    # ==========================================

    def get_countdown(self):

        import math

        elapsed = time.monotonic() - self.start_time

        return max(
            0,
            math.ceil(self.countdown - elapsed)
        )

    # ==========================================
    # MENGHITUNG PROGRESS
    # ==========================================

    def get_progress(self):

        return len(self.samples) / self.target_samples

    # ==========================================
    # MENGAMBIL HASIL REKAMAN
    # ==========================================

    def get_samples(self):

        return copy.deepcopy(self.samples)