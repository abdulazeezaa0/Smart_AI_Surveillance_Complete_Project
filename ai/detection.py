import threading

from ultralytics import YOLO
from .config import MODEL_PATH, CONFIDENCE_THRESHOLD


_shared_detector = None
_detector_lock = threading.Lock()


class Detector:
    def __init__(self):
        self.model = YOLO(MODEL_PATH)

    def detect(self, frame):
        with _detector_lock:
            results = self.model.predict(
                source=frame,
                conf=CONFIDENCE_THRESHOLD,
                imgsz=640,
                max_det=50,
                verbose=False
            )
        detections = []
        if not results:
            return detections

        boxes = results[0].boxes
        names = results[0].names

        for box in boxes:
            xyxy = box.xyxy[0].tolist()
            confidence = float(box.conf[0])
            class_id = int(box.cls[0])
            detections.append({
                "class_id": class_id,
                "class_name": names[class_id],
                "confidence": confidence,
                "box": tuple(int(v) for v in xyxy),
            })
        return detections


def get_shared_detector():
    global _shared_detector
    if _shared_detector is None:
        with _detector_lock:
            if _shared_detector is None:
                _shared_detector = Detector()
    return _shared_detector
