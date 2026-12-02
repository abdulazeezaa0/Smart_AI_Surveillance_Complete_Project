import threading
from pathlib import Path

import cv2
from django.core.files import File
from django.db import close_old_connections

from .behavior import BehaviorAnalyzer
from .decision_engine import DecisionEngine
from .tracking import CentroidTracker
from .zone_detection import RestrictedZone
from .event_overlay import draw_event_overlay
from .config import VIDEO_ANALYSIS_FRAME_SKIP
from alerts.alert_manager import AlertManager


DANGEROUS_LABELS = {"knife", "gun", "weapon", "fire", "smoke", "flame"}


def format_video_time(seconds):
    seconds = max(0, int(seconds or 0))
    return f"{seconds // 3600:02d}:{(seconds % 3600) // 60:02d}:{seconds % 60:02d}"


class VideoAnalyzer:
    def __init__(self, analysis):
        self.analysis = analysis
        self.detector = None
        self.tracker = CentroidTracker()
        self.behavior = BehaviorAnalyzer()
        self.decision = DecisionEngine()
        self.zone = RestrictedZone()
        self.seen_event_types = set()
        self.alerts = AlertManager()

    def start(self):
        threading.Thread(target=self.run, daemon=True, name=f"video-analysis-{self.analysis.pk}").start()

    def run(self):
        close_old_connections()
        capture = None
        writer = None
        output_path = None
        try:
            from .detection import get_shared_detector
            self.detector = get_shared_detector()
            self.analysis.status = "PROCESSING"
            self.analysis.progress = 0
            self.analysis.save(update_fields=["status", "progress"])

            source_path = Path(self.analysis.video.path).resolve()
            if not source_path.exists():
                raise RuntimeError(f"Uploaded video file not found at {source_path}")

            capture = cv2.VideoCapture(str(source_path))
            if not capture.isOpened():
                raise RuntimeError("The uploaded video could not be opened. Check its format and codec.")

            fps = capture.get(cv2.CAP_PROP_FPS)
            if not fps or fps <= 0 or fps != fps:
                fps = 25.0

            frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH) or 640)
            height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT) or 480)
            if width <= 0:
                width = 640
            if height <= 0:
                height = 480

            duration = frame_count / fps if frame_count > 0 else 0
            self.analysis.duration_seconds = duration
            self.analysis.save(update_fields=["duration_seconds"])

            output_path = source_path.with_name(f"{source_path.stem}_analyzed.mp4")
            
            # Try multiple fourcc codecs for VideoWriter fallback
            for codec in ["mp4v", "avc1", "H264", "XVID", "MJPG"]:
                try:
                    w = cv2.VideoWriter(str(output_path), cv2.VideoWriter_fourcc(*codec), fps, (width, height))
                    if w.isOpened():
                        writer = w
                        break
                except Exception:
                    continue

            frame_number = 0
            sampled_frames = 0
            cached_events = []
            cached_detections = []
            cached_people = []

            while True:
                ok, frame = capture.read()
                if not ok or frame is None:
                    break

                frame_number += 1
                timestamp = frame_number / fps

                if frame_number == 1 or frame_number % VIDEO_ANALYSIS_FRAME_SKIP == 0:
                    try:
                        frame_events, detections, people = self.process_frame(frame, width, height)
                    except Exception as exc:
                        print(f"Error processing frame {frame_number}: {exc}", flush=True)
                        frame_events, detections, people = [], [], []
                    cached_events = frame_events
                    cached_detections = detections
                    cached_people = people
                    sampled_frames += 1
                else:
                    frame_events = cached_events
                    detections = cached_detections
                    people = cached_people

                for event in frame_events:
                    event_type = event.get("event_type")
                    if not event_type or event_type in self.seen_event_types:
                        continue
                    self.seen_event_types.add(event_type)
                    if event.get("requires_alarm"):
                        try:
                            self.alerts.trigger(event)
                        except Exception:
                            pass
                    self.record_event(event, timestamp)

                try:
                    self.draw_frame(frame, detections, people, frame_events, timestamp)
                except Exception as exc:
                    print(f"Error drawing overlay on frame {frame_number}: {exc}", flush=True)

                if writer is not None and writer.isOpened():
                    writer.write(frame)

                if frame_count > 0:
                    if frame_number % max(1, int(fps)) == 0 or frame_number == frame_count:
                        self.analysis.progress = min(99, int((frame_number / frame_count) * 100))
                        self.analysis.save(update_fields=["progress"])
                else:
                    if frame_number % max(1, int(fps)) == 0:
                        self.analysis.progress = min(95, self.analysis.progress + 5)
                        self.analysis.save(update_fields=["progress"])

            if writer is not None:
                writer.release()
                writer = None

            if output_path and output_path.exists() and output_path.stat().st_size > 0:
                with open(output_path, "rb") as analyzed_file:
                    self.analysis.analyzed_video.save(output_path.name, File(analyzed_file), save=False)
            else:
                with open(source_path, "rb") as orig_file:
                    self.analysis.analyzed_video.save(source_path.name, File(orig_file), save=False)

            self.analysis.progress = 100
            self.analysis.status = "COMPLETED"
            self.analysis.overall_result = "Dangerous Event Detected" if self.analysis.dangerous_events else "No dangerous events"
            self.analysis.save()

        except Exception as exc:
            import traceback
            traceback.print_exc()
            self.analysis.status = "FAILED"
            self.analysis.error_message = str(exc)
            self.analysis.save(update_fields=["status", "error_message"])
        finally:
            if capture is not None:
                capture.release()
            if writer is not None:
                writer.release()
            if output_path and output_path.exists():
                try:
                    output_path.unlink(missing_ok=True)
                except Exception:
                    pass
            close_old_connections()

    def process_frame(self, frame, width, height):
        detections = self.detector.detect(frame)
        people = self.tracker.update(detections)
        events = self.behavior.analyze(people, width, height)
        events.extend(self.behavior.analyze_scene(detections))
        person_count = len(people)
        self.analysis.persons_detected = max(self.analysis.persons_detected, person_count)
        if person_count >= 4:
            events.append({"event_type": "crowd", "severity": "HIGH", "confidence": 1.0, "description": "Crowd detected.", "boxes": [person["box"] for person in people]})
        for detection in detections:
            label = detection.get("class_name", "").lower()
            if any(word in label for word in DANGEROUS_LABELS):
                event_type = "fire" if "fire" in label or "flame" in label else "smoke" if "smoke" in label else "threat_object"
                events.append({"event_type": event_type, "severity": "CRITICAL", "confidence": detection.get("confidence", 0.5), "description": f"{detection.get('class_name', 'Object')} detected.", "boxes": [detection["box"]]})
        for person in people:
            if "box" in person:
                center = self.tracker.center(person["box"])
                if self.zone.contains(center, width, height):
                    events.append({"event_type": "restricted_area_intrusion", "severity": "HIGH", "track_id": person.get("track_id"), "confidence": person.get("confidence", 0.5), "description": "Restricted-area entry detected.", "boxes": [person["box"]]})
        return self.decision.evaluate(events), detections, people

    def record_event(self, event, timestamp):
        from events.models import DetectionEvent
        dangerous = event.get("severity") in {"HIGH", "CRITICAL"}
        event_type = event.get("event_type", "emergency")
        camera = self.analysis.camera
        location = camera.location if camera else self.analysis.location

        DetectionEvent.objects.create(
            camera=camera,
            video=self.analysis,
            source="UPLOADED_VIDEO",
            location=location,
            zone=self.analysis.zone,
            video_time_seconds=timestamp,
            event_type=event_type,
            severity=event.get("severity", "LOW"),
            confidence=event.get("confidence", 0),
            track_id=event.get("track_id"),
            description=f"{event.get('description', '')} Time in video: {format_video_time(timestamp)}"
        )
        self.analysis.dangerous_events += int(dangerous)
        self.analysis.falls_detected += int(event_type == "possible_fall")
        self.analysis.fire_smoke_detections += int(event_type in {"fire", "smoke"})
        self.analysis.restricted_violations += int(event_type == "restricted_area_intrusion")
        if self.analysis.first_detection_seconds is None:
            self.analysis.first_detection_seconds = timestamp
        self.analysis.last_detection_seconds = timestamp
        self.analysis.save(update_fields=[
            "dangerous_events", "falls_detected", "fire_smoke_detections",
            "restricted_violations", "first_detection_seconds", "last_detection_seconds"
        ])

    def draw_frame(self, frame, detections, people, events, timestamp):
        for detection in detections:
            box = detection.get("box", (0, 0, 0, 0))
            x1, y1, x2, y2 = int(box[0]), int(box[1]), int(box[2]), int(box[3])
            cv2.rectangle(frame, (x1, y1), (x2, y2), (30, 220, 90), 2)
            cv2.putText(frame, f"{detection.get('class_name', '')} {detection.get('confidence', 0):.2f}", (x1, max(20, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (30, 220, 90), 2)
        for person in people:
            box = person.get("box", (0, 0, 0, 0))
            x, y = self.tracker.center(box)
            cv2.putText(frame, f"ID {person.get('track_id', 0)}", (int(x), int(y)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 180, 40), 2)
        if any(event.get("severity") in {"HIGH", "CRITICAL"} for event in events):
            cv2.rectangle(frame, (0, 0), (frame.shape[1] - 1, frame.shape[0] - 1), (0, 0, 255), 8)
            cv2.putText(frame, "DANGER ALERT", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3)
        camera_name = self.analysis.camera.name if self.analysis.camera else "Uploaded Video"
        location_name = self.analysis.camera.location if self.analysis.camera else self.analysis.location
        draw_event_overlay(frame, events, camera_name, location_name, self.analysis.zone, format_video_time(timestamp))
        cv2.putText(frame, format_video_time(timestamp), (20, frame.shape[0] - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)