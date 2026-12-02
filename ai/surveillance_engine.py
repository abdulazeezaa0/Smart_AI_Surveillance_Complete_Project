import time
import cv2

from .camera import Camera
from .detection import Detector
from .tracking import CentroidTracker
from .zone_detection import RestrictedZone
from .behavior import BehaviorAnalyzer
from .decision_engine import DecisionEngine
from alerts.alert_manager import AlertManager
from .event_overlay import draw_event_overlay

try:
    from events.models import Camera as CameraModel, DetectionEvent
except Exception:
    CameraModel = None
    DetectionEvent = None


class SurveillanceEngine:
    def __init__(self):
        self.camera = Camera()
        self.detector = Detector()
        self.tracker = CentroidTracker()
        self.zone = RestrictedZone()
        self.behavior = BehaviorAnalyzer()
        self.decision = DecisionEngine()
        self.alerts = AlertManager()
        self.live_camera = self._get_or_create_camera_record()

    def _get_or_create_camera_record(self):
        if CameraModel is None:
            return None
        return CameraModel.objects.filter(status="ONLINE").order_by("id").first()

    def _persist_event(self, event):
        if DetectionEvent is None or self.live_camera is None:
            return

        DetectionEvent.objects.create(
            camera=self.live_camera,
            location=self.live_camera.location,
            zone="Restricted Zone" if event.get("event_type") == "restricted_area_intrusion" else "General",
            event_type=event["event_type"],
            severity=event.get("severity", "LOW"),
            confidence=float(event.get("confidence", 0.0)),
            track_id=event.get("track_id"),
            description=event.get("description", "AI surveillance event detected."),
        )

    def run(self):
        if not self.camera.is_opened():
            raise RuntimeError("Could not open camera/video source.")

        previous_time = time.time()

        while True:
            ok, frame = self.camera.read()
            if not ok:
                print("No frame received. Stopping.")
                break

            height, width = frame.shape[:2]
            detections = self.detector.detect(frame)
            people = self.tracker.update(detections)

            events = self.behavior.analyze(people, width, height)
            events.extend(self.behavior.analyze_scene(detections))

            for detection in detections:
                label = detection["class_name"].lower()
                if any(word in label for word in {"knife", "gun", "weapon", "fire", "smoke", "flame"}):
                    event_type = "fire" if "fire" in label or "flame" in label else "smoke" if "smoke" in label else "threat_object"
                    events.append({
                        "event_type": event_type,
                        "severity": "CRITICAL",
                        "confidence": detection["confidence"],
                        "description": f"{detection['class_name']} detected.",
                        "boxes": [detection["box"]],
                    })

            for person in people:
                if self.zone.contains(
                    ((person["box"][0] + person["box"][2]) // 2,
                     (person["box"][1] + person["box"][3]) // 2),
                    width, height
                ):
                    events.append({
                        "event_type": "restricted_area_intrusion",
                        "severity": "HIGH",
                        "track_id": person["track_id"],
                        "confidence": person["confidence"],
                        "description": f"Person {person['track_id']} entered the restricted area.",
                        "boxes": [person["box"]],
                    })

            confirmed = self.decision.evaluate(events)

            for event in confirmed:
                if event["requires_alarm"]:
                    self.alerts.trigger(event)
                self._persist_event(event)

            # Draw detections.
            for detection in detections:
                x1, y1, x2, y2 = detection["box"]
                label = f"{detection['class_name']} {detection['confidence']:.2f}"
                cv2.rectangle(frame, (x1, y1), (x2, y2), (30, 220, 90), 2)
                cv2.putText(frame, label, (x1, max(20, y1 - 8)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (30, 220, 90), 2)

            for person in people:
                x, y = self.tracker.center(person["box"])
                cv2.putText(frame, f"ID {person['track_id']}", (x, y),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 180, 40), 2)

            zx1, zy1, zx2, zy2 = self.zone.pixels(width, height)
            cv2.rectangle(frame, (zx1, zy1), (zx2, zy2), (40, 80, 255), 2)
            cv2.putText(frame, "RESTRICTED ZONE", (zx1, max(25, zy1 - 10)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (40, 80, 255), 2)

            current = time.time()
            fps = 1 / max(current - previous_time, 1e-6)
            previous_time = current

            cv2.rectangle(frame, (10, 10), (280, 80), (20, 20, 20), -1)
            cv2.putText(frame, "SMART AI SURVEILLANCE", (20, 35),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)
            cv2.putText(frame, f"FPS: {fps:.1f}  People: {len(people)}", (20, 62),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (80, 220, 255), 2)

            draw_event_overlay(frame, confirmed, self.live_camera.name if self.live_camera else "Live Camera", self.live_camera.location if self.live_camera else "Local Webcam", "Restricted Zone")

            cv2.imshow("Smart AI Surveillance", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

        self.camera.release()
        cv2.destroyAllWindows()
