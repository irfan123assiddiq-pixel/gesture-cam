<p align="center">
  <img src="branding/gesturecam-logo.png" width="620" alt="GestureCam">
</p>

# GestureCam

Turn a hand pose into a sticker that follows your head. GestureCam is a Windows webcam app with a pixel art interface, custom gestures and optional video output through OBS Virtual Camera.

Record **one or two hands as a single pose**. For example, hold both palms beside your head for one reaction, then move them under your chin for another. GestureCam uses hand shape and position relative to your face to choose one sticker at a time.

![GestureCam with the filter inventory, tolerance slider and virtual camera controls](docs/gesturecam.jpg)

[Setup](#setup) · [Custom gestures](#custom-gestures) · [Video calls](#video-calls) · [Troubleshooting](#troubleshooting)

## Setup

Use a webcam and 64-bit Windows with [Python 3.11](https://www.python.org/downloads/windows/). Include Tcl/Tk and the Python Launcher during Python installation. OBS Studio is optional unless you want to send video to a meeting app.

### Double-click to start

1. [Download the ZIP](https://github.com/irfan123assiddiq-pixel/gesture-cam/archive/refs/heads/main.zip) and extract the entire folder to a writable location, such as Documents.
2. Open **GestureCam.bat**. The launcher creates a local Python environment and downloads dependencies on first use. Keep the terminal open while using the app.
3. Click **Start camera**, select **Filter** and leave room above your head. Show an open palm and move your head to see the sticker follow you.

To launch from the desktop, make a shortcut to **GestureCam.bat**. In the shortcut properties, choose **Change Icon** and select [branding/gesturecam.ico](branding/gesturecam.ico). Keep the shortcut target and the branding folder in place.

### PowerShell setup

For a fresh checkout with Git installed, run these commands.

```powershell
git clone https://github.com/irfan123assiddiq-pixel/gesture-cam.git
cd gesture-cam
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

## Default filters

| Gesture | Hand pose | Original sticker |
| --- | --- | --- |
| Open Palm | Spread your fingers | Baka |
| Peace | Raise your index and middle fingers | Is this ragebait? |
| Fist | Close your hand | Yaudah mau gmna lagi |
| Thumbs Up | Raise your thumb | Waduh |

Choose a sticker in **Inventory** and click **Pin** to keep it on screen. Click **Unpin** to switch back to gesture control. Adjust **Size** and **Gap** to change the sticker's size and height. Enable **Landmarks** to see hand tracking in your local preview.

## Custom gestures

1. Click **+ New gesture** and give the pose a unique name.
2. Choose a default sticker or click **Browse for an image**.
3. Keep your face and fingers visible. Hold one or both hands in position until GestureCam collects 24 samples.
4. Lower your hands, then repeat the pose. Use **Re-record** to update the pose without replacing its sticker.

**Tolerance** starts at 80%. Move toward **Strict** if similar poses trigger the wrong sticker. Move toward **Loose** if small variations prevent a match. The percentage controls matching tolerance, not recognition accuracy.

Use **Change sticker** to replace an image. Supported formats include PNG, JPEG, WebP, BMP, TIFF and GIF. Animated images use their first frame. Imports are limited to 25 MB and 40 megapixels.

**Delete** removes a custom gesture. For default filters, it hides the filter and disables its trigger. Click **Restore defaults** to bring removed defaults back.

## Video calls

1. Install [OBS Studio](https://obsproject.com/download) and close it. Leave its virtual camera stopped so GestureCam can use it.
2. Start your webcam in GestureCam and click **Start virtual cam**.
3. When **OBS LIVE** appears, choose **OBS Virtual Camera** as the video source in Discord, Google Meet or Zoom.
4. Check the preview before joining a call. Click **Stop virtual cam** when finished.

Filter mode sends the camera image with the sticker. Landmarks and controls stay in the local preview. Photo mode sends the camera image without the sticker or photo thumbnail. Recording a new gesture stops virtual output after confirmation. Restart it manually when ready.

## Photos

Select **Photo** and use the on-screen controls or hold a gesture for about 0.4 seconds.

| Gesture | Action |
| --- | --- |
| Open Palm | Take a photo |
| Peace | Start a three-second timer |
| Fist | Cancel the timer |
| Thumbs Up | Save the pending photo |

Click **Retake** to discard the pending photo or **Open folder** to view saved photos.

## Local data

GestureCam processes camera frames locally. Pose samples, imported stickers and preferences are stored in `%USERPROFILE%\.gesture_cam`. Saved photos go into `photos` inside the application directory. Share a clean repository ZIP to keep personal photos and local environments private.

## Troubleshooting

| Problem | Try this |
| --- | --- |
| Camera unavailable | Close other apps using the physical webcam and check Windows camera permissions. GestureCam uses camera index 0. |
| Missing sticker | Keep your face visible, leave space above your head and check that the filter is enabled. |
| Sticker never changes | Click **Unpin**. For a two-hand gesture, record both hands together. |
| Similar gestures get mixed up | Re-record with your face visible, then move the tolerance slider toward Strict. |
| Video call shows no sticker | Select **Filter** in GestureCam and **OBS Virtual Camera** in your meeting app. |
| Virtual camera missing | Close OBS, restart the meeting app and see the [OBS troubleshooting guide](https://obsproject.com/kb/virtual-camera-troubleshooting). |

## Project files

| File | Purpose |
| --- | --- |
| [app.py](app.py) and [pixel_ui.py](pixel_ui.py) | Tkinter desktop interface and camera controls |
| [live_filters.py](live_filters.py) and [custom_gesture.py](custom_gesture.py) | Pose matching, face-relative positions and gesture storage |
| [head_filter.py](head_filter.py) | Face tracking and sticker placement |
| [sticker_upload.py](sticker_upload.py) and [sticker_overlay.py](sticker_overlay.py) | Image imports and sticker loading |
| [gesture_control.py](gesture_control.py) | Built-in gestures and photo controls |
| [virtual_camera.py](virtual_camera.py) | OBS output through pyvirtualcam |
| [requirements.txt](requirements.txt) | MediaPipe, OpenCV, NumPy, Pillow and pyvirtualcam |

## Roadmap

- Camera and resolution selection
- Animated stickers
- A standalone Windows installer

[Report a problem](https://github.com/irfan123assiddiq-pixel/gesture-cam/issues) with your Windows and Python versions, steps to reproduce it and the error message. Remove personal details from screenshots before sharing.
