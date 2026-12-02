from datetime import datetime

import cv2


EVENT_LABELS = {
    "possible_fall": ("PERSON FALLING DOWN", "Possible fall detected."),
    "prolonged_inactivity": ("PERSON LYING / INACTIVE", "Person has remained unusually still."),
    "medical_emergency": ("MEDICAL EMERGENCY", "Sudden collapse or unusual inactivity detected."),
    "restricted_area_intrusion": ("UNAUTHORIZED ENTRY", "Person entered the restricted zone."),
    "running_restricted_area": ("RUNNING IN RESTRICTED AREA", "Unusual running detected in the restricted zone."),
    "crowd": ("SUDDEN CROWD GATHERING", "Unusual crowd density detected."),
    "physical_fight": ("PHYSICAL FIGHT / VIOLENCE", "Possible physical fight detected."),
    "person_chased": ("PERSON BEING CHASED", "Suspicious pursuit movement detected."),
    "possible_robbery": ("ROBBERY / SUSPICIOUS TAKING", "Possible taking of another person's belongings."),
    "possible_property_damage": ("PROPERTY DAMAGE", "Suspicious impact or damage movement detected."),
    "accident": ("ACCIDENT DETECTION", "Possible person or vehicle accident detected."),
    "vehicle_collision": ("VEHICLE COLLISION", "Possible vehicle collision detected."),
    "vehicle_tampering": ("VEHICLE DAMAGE / THEFT ATTEMPT", "Person is attempting to tamper with or damage a vehicle."),
    "emergency": ("EMERGENCY SITUATION", "Multiple unusual signals require attention."),
    "threat_object": ("DANGEROUS OBJECT", "Potential dangerous object detected."),
    "fire": ("FIRE DETECTED", "Fire or flame detected."),
    "smoke": ("SMOKE DETECTED", "Smoke detected."),
}


def event_label(event):
    return EVENT_LABELS.get(
        event.get("event_type"),
        (event.get("event_type", "ALERT").replace("_", " ").upper(), event.get("description", "Alert detected.")),
    )


def draw_event_overlay(frame, events, camera_name, location, zone, timestamp=None):
    height, width = frame.shape[:2]
    dangerous = [event for event in events if event.get("severity") in {"HIGH", "CRITICAL"}]
    for event in dangerous:
        title, message = event_label(event)
        color = (0, 0, 255)
        for box in event.get("boxes", []):
            x1, y1, x2, y2 = box
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 4)
            cv2.putText(frame, title, (x1, max(24, y1 - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.62, color, 2)

        cv2.rectangle(frame, (0, 0), (width - 1, min(height - 1, 112)), (0, 0, 120), -1)
        cv2.rectangle(frame, (0, 0), (width - 1, min(height - 1, 112)), color, 4)
        cv2.putText(frame, f"WARNING: {title}", (16, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2)
        cv2.putText(frame, message[:85], (16, 58), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 1)
        event_time = timestamp if isinstance(timestamp, str) else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        details = f"Camera: {camera_name} | Zone: {zone or 'General'} | Time: {event_time}"
        cv2.putText(frame, details[:140], (16, 88), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (220, 220, 220), 1)
        break

    if dangerous:
        cv2.rectangle(frame, (0, 0), (width - 1, height - 1), (0, 0, 255), 8)
