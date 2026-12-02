import time
from collections import defaultdict, deque
from .config import INACTIVITY_SECONDS, FALL_CONFIRM_FRAMES

class BehaviorAnalyzer:
    def __init__(self):
        self.history = defaultdict(lambda: deque(maxlen=30))
        self.last_movement = {}
        self.fall_frames = defaultdict(int)
        self.previous_people = {}
        self.crowd_frames = 0
        self.interaction_frames = defaultdict(int)

    @staticmethod
    def _event(event_type, severity, description, boxes, confidence=0.7, track_id=None):
        return {
            "event_type": event_type,
            "severity": severity,
            "confidence": confidence,
            "description": description,
            "boxes": [tuple(int(value) for value in box) for box in boxes],
            "track_id": track_id,
        }

    def analyze(self, people, frame_width, frame_height):
        now = time.time()
        events = []

        current_centers = {}
        current_speeds = {}
        for person in people:
            track_id = person.get("track_id")
            if track_id is None:
                continue

            x1, y1, x2, y2 = person["box"]
            center = ((x1 + x2) // 2, (y1 + y2) // 2)
            current_centers[track_id] = center
            self.history[track_id].append((now, center))

            # Simple inactivity heuristic.
            moved = False
            previous = list(self.history[track_id])[-2:]
            if len(previous) == 2:
                (t0, c0), (t1, c1) = previous
                if abs(c1[0] - c0[0]) + abs(c1[1] - c0[1]) > 8:
                    moved = True

            if moved:
                self.last_movement[track_id] = now
            else:
                self.last_movement.setdefault(track_id, now)

            if now - self.last_movement[track_id] >= INACTIVITY_SECONDS:
                events.append(self._event("prolonged_inactivity", "MEDIUM", f"Person {track_id} has shown very little movement.", [person["box"]], person["confidence"], track_id))
                if center[1] > frame_height * 0.55:
                    events.append(self._event("medical_emergency", "CRITICAL", f"Person {track_id} may need medical assistance.", [person["box"]], person["confidence"], track_id))

            # Conservative visual fall heuristic: wide/short box + repeated frames.
            box_width = max(1, x2 - x1)
            box_height = max(1, y2 - y1)
            horizontal = box_width > box_height * 1.25
            low_in_frame = center[1] > frame_height * 0.55

            if horizontal and low_in_frame:
                self.fall_frames[track_id] += 1
            else:
                self.fall_frames[track_id] = max(0, self.fall_frames[track_id] - 1)

            if self.fall_frames[track_id] >= FALL_CONFIRM_FRAMES:
                events.append(self._event("possible_fall", "HIGH", f"Possible fall involving person {track_id}.", [person["box"]], person["confidence"], track_id))

            if len(self.history[track_id]) >= 2:
                old_center = self.history[track_id][-2][1]
                current_speeds[track_id] = abs(center[0] - old_center[0]) + abs(center[1] - old_center[1])

        if len(people) >= 4:
            self.crowd_frames += 1
        else:
            self.crowd_frames = max(0, self.crowd_frames - 1)
        if len(people) >= 4 and self.crowd_frames <= 3:
            events.append(self._event("crowd", "HIGH", "Four or more people gathered in one camera view.", [person["box"] for person in people], 0.8))

        person_pairs = []
        for index, first in enumerate(people):
            first_center = current_centers.get(first.get("track_id"))
            if first_center is None:
                continue
            for second in people[index + 1:]:
                second_center = current_centers.get(second.get("track_id"))
                if second_center is None:
                    continue
                distance = ((first_center[0] - second_center[0]) ** 2 + (first_center[1] - second_center[1]) ** 2) ** 0.5
                if distance < max(80, frame_width * 0.12):
                    person_pairs.append((first, second))
                    pair_key = tuple(sorted((first["track_id"], second["track_id"])))
                    self.interaction_frames[pair_key] += 1
                    if current_speeds.get(first["track_id"], 0) > 12 and current_speeds.get(second["track_id"], 0) > 12 and self.interaction_frames[pair_key] >= 2:
                        events.append(self._event("physical_fight", "CRITICAL", "Two nearby people show repeated high movement.", [first["box"], second["box"]], 0.62))
                    elif current_speeds.get(first["track_id"], 0) > 16 or current_speeds.get(second["track_id"], 0) > 16:
                        events.append(self._event("possible_robbery", "HIGH", "Nearby people show a possible taking interaction.", [first["box"], second["box"]], 0.5))

        for person in people:
            track_id = person.get("track_id")
            if track_id is not None and track_id in current_centers:
                if current_speeds.get(track_id, 0) > 18 and current_centers[track_id][0] > frame_width * 0.60:
                    events.append(self._event("running_restricted_area", "HIGH", "Fast movement detected inside the restricted area.", [person["box"]], 0.6, track_id))

        for first, second in person_pairs:
            first_speed = current_speeds.get(first["track_id"], 0)
            second_speed = current_speeds.get(second["track_id"], 0)
            if max(first_speed, second_speed) > 14 and min(first_speed, second_speed) < 7:
                events.append(self._event("person_chased", "HIGH", "One person is moving quickly near a slower person.", [first["box"], second["box"]], 0.52))

        if len(people) >= 2 and current_speeds and max(current_speeds.values()) > 25:
            events.append(self._event("emergency", "CRITICAL", "Sudden high-speed movement requires attention.", [person["box"] for person in people], 0.45))

        self.previous_people = current_centers

        return events

    @staticmethod
    def analyze_scene(detections):
        vehicles = [detection for detection in detections if detection["class_name"].lower() in {"car", "truck", "bus", "motorcycle", "bicycle"}]
        people = [detection for detection in detections if detection["class_name"].lower() == "person"]
        events = []

        def overlap(first, second):
            ax1, ay1, ax2, ay2 = first
            bx1, by1, bx2, by2 = second
            x1, y1 = max(ax1, bx1), max(ay1, by1)
            x2, y2 = min(ax2, bx2), min(ay2, by2)
            intersection = max(0, x2 - x1) * max(0, y2 - y1)
            first_area = max(1, (ax2 - ax1) * (ay2 - ay1))
            second_area = max(1, (bx2 - bx1) * (by2 - by1))
            return intersection / min(first_area, second_area)

        for index, vehicle in enumerate(vehicles):
            for other in vehicles[index + 1:]:
                if overlap(vehicle["box"], other["box"]) > 0.15:
                    events.append(BehaviorAnalyzer._event("vehicle_collision", "CRITICAL", "Overlapping vehicle detections suggest a collision.", [vehicle["box"], other["box"]], min(vehicle["confidence"], other["confidence"])))
            for person in people:
                if overlap(vehicle["box"], person["box"]) > 0.2:
                    events.append(BehaviorAnalyzer._event("accident", "CRITICAL", "A person and vehicle detections overlap.", [vehicle["box"], person["box"]], min(vehicle["confidence"], person["confidence"])))
                else:
                    vx1, vy1, vx2, vy2 = vehicle["box"]
                    px1, py1, px2, py2 = person["box"]
                    vehicle_center = ((vx1 + vx2) / 2, (vy1 + vy2) / 2)
                    person_center = ((px1 + px2) / 2, (py1 + py2) / 2)
                    distance = ((vehicle_center[0] - person_center[0]) ** 2 + (vehicle_center[1] - person_center[1]) ** 2) ** 0.5
                    vehicle_size = max(vx2 - vx1, vy2 - vy1)
                    if distance < max(120, vehicle_size * 1.5):
                        events.append(BehaviorAnalyzer._event("vehicle_tampering", "CRITICAL", "Person may be attempting to damage or steal the vehicle.", [person["box"], vehicle["box"]], min(vehicle["confidence"], person["confidence"])))

        return events
