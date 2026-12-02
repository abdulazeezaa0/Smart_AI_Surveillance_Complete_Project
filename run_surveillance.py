import os
import sys
import time
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django

django.setup()

import numpy as np

from ai.surveillance_engine import SurveillanceEngine
from ai.event_overlay import draw_event_overlay
from ai.camera import Camera

STREAM_HOST = os.getenv("STREAM_HOST", "0.0.0.0")
STREAM_PORT = int(os.getenv("STREAM_PORT", "8001"))


class StreamState:
    latest_frame = None


# Create an immediate standby frame so connecting clients receive video right away
_init_img = np.zeros((480, 640, 3), dtype=np.uint8)
cv2.putText(_init_img, "AI CAMERA CONNECTING...", (90, 240),
            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (57, 229, 140), 2)
_, _buf = cv2.imencode(".jpg", _init_img)
StreamState.latest_frame = _buf.tobytes()


class MJPEGHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/camera/feed/":
            self.send_response(404)
            self.end_headers()
            return

        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
        self.send_header("Cache-Control", "no-cache, private, no-store, must-revalidate")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()

        while True:
            frame_bytes = StreamState.latest_frame
            if frame_bytes is None:
                time.sleep(0.04)
                continue
            try:
                self.wfile.write(b"--frame\r\n")
                self.wfile.write(b"Content-Type: image/jpeg\r\n\r\n")
                self.wfile.write(frame_bytes)
                self.wfile.write(b"\r\n")
                self.wfile.flush()
                time.sleep(0.04)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                break

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    engine = SurveillanceEngine()

    def run_stream_server():
        try:
            httpd = ThreadingHTTPServer((STREAM_HOST, STREAM_PORT), MJPEGHandler)
            print(f"[*] Live stream server listening at http://{STREAM_HOST}:{STREAM_PORT}/camera/feed/", flush=True)
            httpd.serve_forever()
        except Exception as e:
            print(f"[!] Stream server error: {e}", flush=True)

    import threading
    stream_thread = threading.Thread(target=run_stream_server, daemon=True)
    stream_thread.start()

    print("[*] Starting AI surveillance loop...", flush=True)
    consecutive_failures = 0
    previous_time = time.time()
    try:
        while True:
            ok, frame = engine.camera.read()
            if not ok or frame is None:
                consecutive_failures += 1
                if consecutive_failures > 40:
                    print("[!] Camera temporarily unavailable, retrying in 1s...", flush=True)
                    time.sleep(1)
                    engine.camera = Camera(engine.camera.source)
                    consecutive_failures = 0
                else:
                    time.sleep(0.05)
                continue
            consecutive_failures = 0

            height, width = frame.shape[:2]
            detections = engine.detector.detect(frame)
            people = engine.tracker.update(detections)
            events = engine.behavior.analyze(people, width, height)
            events.extend(engine.behavior.analyze_scene(detections))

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
                center_x = (person["box"][0] + person["box"][2]) // 2
                center_y = (person["box"][1] + person["box"][3]) // 2
                if engine.zone.contains((center_x, center_y), width, height):
                    events.append({
                        "event_type": "restricted_area_intrusion",
                        "severity": "HIGH",
                        "track_id": person["track_id"],
                        "confidence": person["confidence"],
                        "description": f"Person {person['track_id']} entered the restricted area.",
                        "boxes": [person["box"]],
                        "requires_alarm": True,
                    })

            confirmed = engine.decision.evaluate(events)
            for event in confirmed:
                if event["requires_alarm"]:
                    engine.alerts.trigger(event)
                engine._persist_event(event)

            for detection in detections:
                x1, y1, x2, y2 = detection["box"]
                label = f"{detection['class_name']} {detection['confidence']:.2f}"
                cv2.rectangle(frame, (x1, y1), (x2, y2), (30, 220, 90), 2)
                cv2.putText(frame, label, (x1, max(20, y1 - 8)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (30, 220, 90), 2)

            for person in people:
                x, y = engine.tracker.center(person["box"])
                cv2.putText(frame, f"ID {person['track_id']}", (x, y),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 180, 40), 2)

            zx1, zy1, zx2, zy2 = engine.zone.pixels(width, height)
            cv2.rectangle(frame, (zx1, zy1), (zx2, zy2), (40, 80, 255), 2)
            cv2.putText(frame, "RESTRICTED ZONE", (zx1, max(25, zy1 - 10)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.65, (40, 80, 255), 2)

            # Professional Surveillance HUD Overlay
            current_time = time.time()
            fps = 1.0 / max(current_time - previous_time, 1e-5)
            previous_time = current_time

            cv2.rectangle(frame, (10, 10), (330, 80), (12, 22, 17), -1)
            cv2.rectangle(frame, (10, 10), (330, 80), (57, 229, 140), 1)
            cv2.putText(frame, "AI SURVEILLANCE ACTIVE", (20, 34),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 2)
            cv2.putText(frame, f"FPS: {fps:.1f} | People: {len(people)} | Detections: {len(detections)}", (20, 60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.44, (57, 229, 140), 1)

            draw_event_overlay(frame, confirmed, "Live Camera", "Local Webcam", "Restricted Zone")

            ok_jpg, buffer = cv2.imencode(".jpg", frame)
            if ok_jpg:
                StreamState.latest_frame = buffer.tobytes()

            time.sleep(0.03)
    except KeyboardInterrupt:
        print("\n[*] Stopping surveillance engine gracefully...", flush=True)
    finally:
        engine.camera.release()
        print("[*] Camera released. Clean exit.", flush=True)
