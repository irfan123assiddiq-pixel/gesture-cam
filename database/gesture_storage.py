import json
import uuid

from pathlib import Path
from datetime import datetime


class GestureStorage:

    def __init__(self):

        self.database_path = (
            Path(__file__).resolve().parent
            / "gestures.json"
        )

        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

    # ==========================================
    # MEMBACA DATABASE
    # ==========================================

    def load_database(self):

        if not self.database_path.exists():

            return {
                "version": 1,
                "gestures": []
            }

        with open(
            self.database_path,
            "r",
            encoding="utf-8"
        ) as file:

            database = json.load(file)

        if (
            not isinstance(database, dict)
            or database.get("version") != 1
            or not isinstance(database.get("gestures"), list)
        ):
            raise ValueError("Format database tidak valid")

        return database

    # ==========================================
    # MENYIMPAN DATABASE
    # ==========================================

    def save_database(self, database):

        temp_path = self.database_path.with_suffix(
            ".json.tmp"
        )

        with open(
            temp_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                database,
                file,
                indent=4,
                ensure_ascii=False,
                allow_nan=False
            )

        temp_path.replace(self.database_path)

    # ==========================================
    # MENYIMPAN GESTURE
    # ==========================================

    def save_gesture(self, name, samples, hand_mode):

        name = name.strip()

        if not name:
            raise ValueError(
                "Nama gesture tidak boleh kosong"
            )

        if not samples:
            raise ValueError(
                "Sampel gesture tidak tersedia"
            )

        database = self.load_database()

        timestamp = datetime.now().isoformat(
            timespec="seconds"
        )

        # Mencari gesture dengan nama yang sama
        for gesture in database["gestures"]:

            if gesture["name"].casefold() == name.casefold():

                if gesture["hand_mode"] != hand_mode:
                    raise ValueError(
                        "Mode tangan berbeda. "
                        "Gunakan nama gesture lain."
                    )

                # Menambahkan sampel tanpa menghapus data lama
                gesture["samples"].extend(samples)

                gesture["sample_count"] = len(
                    gesture["samples"]
                )

                gesture["updated_at"] = timestamp

                self.save_database(database)

                return gesture

        # Membuat gesture baru
        new_gesture = {

            "id": str(uuid.uuid4()),

            "name": name,

            "type": "static",

            "hand_mode": hand_mode,

            "sample_count": len(samples),

            "samples": samples,

            "sticker": None,

            "settings": {
                "duration": 5,
                "scale": 1.3,
                "cooldown": 2,
                "mode": "duration",
                "follow_face": True,
                "follow_rotation": True,
                "enabled": True
            },

            "created_at": timestamp,

            "updated_at": timestamp
        }

        database["gestures"].append(new_gesture)

        self.save_database(database)

        return new_gesture

    # ==========================================
    # MENGAMBIL SEMUA GESTURE
    # ==========================================

    def get_all_gestures(self):

        database = self.load_database()

        return database["gestures"]

    # ==========================================
    # MENCARI GESTURE BERDASARKAN NAMA
    # ==========================================

    def get_gesture(self, name):

        gestures = self.get_all_gestures()

        for gesture in gestures:

            if gesture["name"].casefold() == name.casefold():

                return gesture

        return None

    # ==========================================
    # MENAMPILKAN DAFTAR GESTURE
    # ==========================================

    def show_gestures(self):

        gestures = self.get_all_gestures()

        print("\n" + "=" * 50)
        print("SAVED GESTURES")
        print("=" * 50)

        if not gestures:

            print("Belum ada gesture tersimpan.")

        else:

            for index, gesture in enumerate(gestures, 1):

                print(
                    f"{index}. {gesture['name']} "
                    f"| Samples: {gesture['sample_count']} "
                    f"| Hand: {gesture['hand_mode']}"
                )

        print("=" * 50)