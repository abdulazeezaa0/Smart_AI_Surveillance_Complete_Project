import sys
import time
import cv2
from .config import CAMERA_SOURCE

class Camera:
    def __init__(self, source=None):
        source = CAMERA_SOURCE if source is None else source
        if isinstance(source, str) and source.isdigit():
            source = int(source)
        self.source = source
        self.cap = self._open_capture(source)
        self._configure_capture()

    def _open_capture(self, source):
        backends = [None]
        if sys.platform.startswith("win") and isinstance(source, int):
            direct_show = getattr(cv2, "CAP_DSHOW", None)
            media_foundation = getattr(cv2, "CAP_MSMF", None)
            backends = [direct_show, media_foundation, None]

        for backend in backends:
            capture = cv2.VideoCapture(source) if backend is None else cv2.VideoCapture(source, backend)
            if capture.isOpened():
                return capture
            capture.release()

        return cv2.VideoCapture()

    def _configure_capture(self):
        if not self.cap or not self.cap.isOpened():
            return
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        self.cap.set(cv2.CAP_PROP_BRIGHTNESS, 0.5)
        self.cap.set(cv2.CAP_PROP_CONTRAST, 0.5)

    def is_opened(self):
        return bool(self.cap and self.cap.isOpened())

    def read(self):
        for _ in range(12):
            ok, frame = self.cap.read()
            if ok and frame is not None and frame.size > 0:
                brightness = float(frame.mean())
                if brightness > 5:
                    frame = self._normalize_frame(frame)
                    return ok, frame
            time.sleep(0.05)
        ok, frame = self.cap.read()
        if ok and frame is not None:
            frame = self._normalize_frame(frame)
        return ok, frame

    def _normalize_frame(self, frame):
        if frame is None or frame.size == 0:
            return frame

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        if float(gray.mean()) < 35:
            frame = cv2.convertScaleAbs(frame, alpha=1.8, beta=35)
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV).astype("float32")
            hsv[:, :, 2] = cv2.normalize(hsv[:, :, 2], None, 0, 255, cv2.NORM_MINMAX)
            frame = cv2.cvtColor(hsv.astype("uint8"), cv2.COLOR_HSV2BGR)
        return frame

    def release(self):
        self.cap.release()
