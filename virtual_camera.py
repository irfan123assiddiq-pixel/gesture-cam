"""Send only the latest clean BGR frame to OBS, independently of Tk."""
import threading
import time

import cv2
import numpy as np


class VirtualCamera:
    def __init__(self, width, height, fps=30):
        # OBS converts frames to 4:2:0 and needs even dimensions.
        self.width, self.height = width - width % 2, height - height % 2
        self.fps = fps
        self.ready = False
        self.error = None
        self._packet = None
        self._stop = threading.Event()
        self.thread = threading.Thread(target=self._run, name="GestureCam OBS", daemon=True)
        self.thread.start()

    def submit(self, bgr):
        if self._stop.is_set():
            return
        if bgr.shape[:2] != (self.height, self.width):
            bgr = cv2.resize(bgr, (self.width, self.height))
        # Nothing drawn later on the preview may reach the virtual device.
        self._packet = time.monotonic(), bgr.copy()

    def close(self):
        self._stop.set()
        self._packet = None
        self.thread.join(timeout=1.0)

    def _run(self):
        try:
            import pyvirtualcam as vc
            from pyvirtualcam.camera import BACKENDS
            if "obs" not in BACKENDS:
                raise RuntimeError("This system does not support the OBS backend.")
            blank = np.zeros((self.height, self.width, 3), dtype=np.uint8)
            with vc.Camera(width=self.width, height=self.height, fps=self.fps,
                           fmt=vc.PixelFormat.BGR, backend="obs") as camera:
                deadline = time.monotonic()
                while not self._stop.is_set():
                    packet = self._packet
                    if packet is not None and time.monotonic() - packet[0] < 1:
                        camera.send(packet[1])
                        self.ready = True
                    else:
                        camera.send(blank)
                    deadline = max(time.monotonic(), deadline + 1/self.fps)
                    self._stop.wait(max(0, deadline - time.monotonic()))
                camera.send(blank)
        except ImportError as exc:
            self.error = ("Virtual camera support is missing. Run this in your .venv:\n"
                          "python -m pip install -r requirements.txt\n\n" + str(exc))
        except Exception as exc:
            self.error = ("OBS Virtual Camera is unavailable. Install OBS Studio "
                          "and stop the virtual camera in OBS before trying again.\n\n" + str(exc))
        finally:
            self.ready = False
