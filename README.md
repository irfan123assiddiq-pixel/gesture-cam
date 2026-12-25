# GestureCam

GestureCam adalah aplikasi webcam untuk Windows yang menampilkan **satu stiker di atas kepala** saat kamu membentuk pose dengan satu atau dua tangan. Stiker mengikuti wajah dan menyesuaikan ukurannya saat kamu mendekat atau menjauh dari kamera.

Rekam dua pose dengan bentuk jari yang sama, misalnya kedua telapak di samping kepala dan kedua telapak di bawah dagu. GestureCam bisa menampilkan stiker berbeda untuk tiap pose karena posisi tangan diukur relatif terhadap wajah.

![Tampilan GestureCam dengan inventori stiker, slider toleransi, dan kontrol kamera virtual](docs/gesturecam.jpg)

[Instalasi](#instalasi) · [Pose kustom](#pose-kustom) · [Kamera virtual](#kamera-virtual) · [Pemecahan masalah](#pemecahan-masalah)

## Instalasi

Siapkan webcam, Windows 64-bit, dan [Python 3.11 64-bit](https://www.python.org/downloads/windows/) dengan Tcl/Tk dan Python Launcher. Koneksi internet diperlukan saat memasang dependensi. OBS Studio hanya diperlukan untuk kamera virtual.

### Klik ganda tanpa VS Code

1. [Unduh ZIP dari cabang main](https://github.com/irfan123assiddiq-pixel/gesture-cam/archive/refs/heads/main.zip) dan ekstrak seluruh isinya ke folder yang bisa ditulis, misalnya Documents.
2. Buka folder yang berisi `app.py`, lalu klik dua kali **GestureCam.bat**. Peluncur membuat lingkungan Python lokal dan memasang dependensi saat pertama kali dijalankan.
3. Biarkan terminal terbuka selama aplikasi berjalan. Untuk penggunaan berikutnya, cukup buka **GestureCam.bat** lagi.

### Melalui PowerShell

Jika Git sudah terpasang, jalankan perintah berikut untuk membuat salinan baru.

```powershell
git clone https://github.com/irfan123assiddiq-pixel/gesture-cam.git
cd gesture-cam
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

## Coba filter pertama

Klik **Nyalakan kamera**, pilih **FILTER**, lalu sisakan ruang di atas kepala. Tunjukkan telapak tangan terbuka ke kamera. Setelah stiker muncul, gerakkan kepala perlahan untuk melihat stiker mengikutimu.

| Gestur bawaan | Cara memperagakan | Stiker awal |
| --- | --- | --- |
| Open Palm | Buka telapak tangan | Baka |
| Peace | Angkat telunjuk dan jari tengah | Is this ragebait? |
| Fist | Kepalkan tangan | Yaudah mau gmna lagi |
| Thumbs Up | Acungkan ibu jari | Waduh |

Pilih gambar di **Inventori** lalu klik **Sematkan** untuk mempertahankan filter tanpa menahan pose. Klik **Lepas** agar gestur kembali mengatur stiker. Gunakan **Ukuran** dan **Jarak** untuk menyesuaikan tampilannya.

## Pose kustom

1. Klik **+ Rekam gestur**, beri nama unik, lalu pilih stiker bawaan atau **Pilih gambar dari komputer**.
2. Pastikan wajah dan semua jari terlihat. Letakkan satu atau dua tangan pada posisi yang ingin kamu rekam.
3. Tahan pose hingga terkumpul 24 sampel. Jika kedua tangan terlihat, aplikasi menyimpannya sebagai satu pose gabungan.
4. Turunkan tangan, lalu ulangi pose. Untuk memperbarui posisinya, pilih gestur di inventori dan klik **Rekam ulang**.

**Toleransi** mengatur seberapa jauh pose boleh berbeda dari rekaman. Mulai dari 80%. Geser ke **Ketat** jika stiker sering tertukar atau ke **Longgar** jika pose sulit dikenali. Angka ini menunjukkan pengaturan toleransi, bukan skor akurasi.

- **Ganti stiker** mengganti gambar tanpa merekam ulang. Format yang didukung mencakup PNG, JPG, WebP, BMP, TIFF, dan GIF. Gambar animasi hanya memakai frame pertama. Batas impor 25 MB dan 40 megapiksel.
- **Hapus** menghapus pose kustom. Untuk filter bawaan, tombol ini menyembunyikan filter dan menonaktifkan pemicunya. Gunakan **Pulihkan bawaan** untuk mengaktifkannya kembali.
- **Kerangka** menampilkan garis tangan pada pratinjau lokal untuk membantu mengecek deteksi.

## Kamera virtual

1. Pasang [OBS Studio](https://obsproject.com/download), lalu tutup OBS. Biarkan GestureCam yang mengaktifkan kamera virtual.
2. Di GestureCam, nyalakan kamera, pilih **FILTER**, dan klik **Aktifkan virtual cam**.
3. Setelah indikator **OBS LIVE** muncul, buka pengaturan video Discord, Google Meet, atau Zoom. Pilih **OBS Virtual Camera** sebagai sumber video.
4. Cek pratinjau sebelum bergabung ke panggilan. Klik **Matikan virtual cam** setelah selesai.

Dalam mode Filter, peserta menerima video dengan stiker. Kerangka tangan, tombol, dan indikator FPS hanya terlihat di GestureCam. Dalam mode Foto, kamera virtual mengirim video kamera tanpa stiker dan tanpa pratinjau foto. Merekam pose baru menghentikan kamera virtual setelah konfirmasi. Aktifkan kembali secara manual setelah selesai.

## Mode foto

Pilih **FOTO**. Gunakan tombol di layar atau tahan salah satu gestur berikut selama sekitar 0,4 detik.

| Gestur | Aksi |
| --- | --- |
| Open Palm | Ambil foto |
| Peace | Mulai hitung mundur tiga detik |
| Fist | Batalkan hitung mundur |
| Thumbs Up | Simpan foto yang sedang ditinjau |

Klik **Ulang** untuk membuang hasil sementara atau **Folder foto** untuk membuka foto yang tersimpan.

## Penyimpanan lokal

GestureCam memproses gambar di komputer. Data pose, salinan stiker impor, dan preferensi disimpan di `%USERPROFILE%\.gesture_cam`. Foto yang disimpan masuk ke folder `photos` di direktori aplikasi. Saat membagikan proyek, gunakan ZIP dari GitHub agar foto dan lingkungan Python pribadimu tidak ikut terkirim.

## Pemecahan masalah

| Gejala | Langkah yang bisa dicoba |
| --- | --- |
| Kamera tidak terbuka | Tutup aplikasi lain yang memakai webcam fisik dan periksa izin kamera Windows. GestureCam membuka perangkat indeks 0. |
| Stiker tidak muncul | Pastikan wajah dan tangan terlihat, sisakan ruang di atas kepala, lalu periksa apakah filter masih ada di inventori. |
| Stiker tidak berubah | Klik **Lepas** jika filter disematkan. Untuk dua tangan, rekam keduanya dalam satu pose. |
| Dua pose di posisi berbeda tertukar | Rekam ulang masing-masing pose dengan wajah terlihat, lalu kurangi toleransi secara bertahap. |
| Discord menampilkan video tanpa stiker | Pastikan mode **FILTER** aktif dan sumber video Discord adalah **OBS Virtual Camera**. |
| OBS Virtual Camera tidak tersedia | Tutup OBS, buka ulang aplikasi rapat, lalu cek [panduan kamera virtual OBS](https://obsproject.com/kb/virtual-camera-troubleshooting). |

## Struktur proyek

| Berkas | Fungsi |
| --- | --- |
| [app.py](app.py) dan [pixel_ui.py](pixel_ui.py) | Antarmuka Tkinter dan kontrol kamera |
| [live_filters.py](live_filters.py) dan [custom_gesture.py](custom_gesture.py) | Pencocokan pose, posisi tangan, dan penyimpanan sampel |
| [head_filter.py](head_filter.py) | Pelacakan wajah dan penempatan stiker |
| [sticker_upload.py](sticker_upload.py) dan [sticker_overlay.py](sticker_overlay.py) | Impor gambar dan pemuatan stiker |
| [gesture_control.py](gesture_control.py) | Gestur bawaan dan kontrol foto |
| [virtual_camera.py](virtual_camera.py) | Pengiriman video melalui pyvirtualcam ke OBS |
| [requirements.txt](requirements.txt) | Dependensi Python, termasuk MediaPipe, OpenCV, NumPy, Pillow, dan pyvirtualcam |

## Ide pengembangan

- Pemilihan webcam dan resolusi dari aplikasi.
- Dukungan stiker animasi.
- Paket instalasi Windows tanpa pemasangan Python terpisah.

Punya laporan masalah? [Buka issue](https://github.com/irfan123assiddiq-pixel/gesture-cam/issues) dan sertakan versi Windows, versi Python, langkah untuk mengulang masalah, serta pesan kesalahan. Samarkan data pribadi sebelum mengunggah tangkapan layar.
