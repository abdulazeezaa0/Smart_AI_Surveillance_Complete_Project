from django.db import models

class Camera(models.Model):
    name = models.CharField(max_length=100)
    location = models.CharField(max_length=200, blank=True)
    source = models.CharField(max_length=300, default="0")
    status = models.CharField(max_length=30, default="OFFLINE")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class VideoAnalysis(models.Model):
    LOCATIONS = [
        ("Main Entrance", "Main Entrance"),
        ("Parking Area", "Parking Area"),
        ("Corridor", "Corridor"),
        ("Storage Area", "Storage Area"),
    ]
    STATUS = [("QUEUED", "Queued"), ("PROCESSING", "Processing"), ("COMPLETED", "Completed"), ("FAILED", "Failed")]
    video = models.FileField(upload_to="uploads/videos/")
    camera = models.ForeignKey(Camera, null=True, blank=True, on_delete=models.SET_NULL)
    analyzed_video = models.FileField(upload_to="analysis/videos/", null=True, blank=True)
    location = models.CharField(max_length=100, choices=LOCATIONS, default="Main Entrance")
    zone = models.CharField(max_length=100, default="General")
    status = models.CharField(max_length=20, choices=STATUS, default="QUEUED")
    progress = models.PositiveSmallIntegerField(default=0)
    duration_seconds = models.FloatField(default=0)
    persons_detected = models.PositiveIntegerField(default=0)
    dangerous_events = models.PositiveIntegerField(default=0)
    falls_detected = models.PositiveIntegerField(default=0)
    fire_smoke_detections = models.PositiveIntegerField(default=0)
    restricted_violations = models.PositiveIntegerField(default=0)
    first_detection_seconds = models.FloatField(null=True, blank=True)
    last_detection_seconds = models.FloatField(null=True, blank=True)
    overall_result = models.CharField(max_length=100, default="No dangerous events")
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.video.name

class DetectionEvent(models.Model):
    EVENT_TYPES = [
        ("restricted_area_intrusion", "Restricted Area Intrusion"),
        ("possible_fall", "Possible Fall"),
        ("prolonged_inactivity", "Prolonged Inactivity"),
        ("threat_object", "Threat Object"),
        ("fire", "Fire"),
        ("smoke", "Smoke"),
        ("crowd", "Crowd"),
        ("suspicious_movement", "Suspicious Movement"),
        ("medical_emergency", "Medical Emergency"),
        ("physical_fight", "Physical Fight / Violence"),
        ("person_chased", "Person Being Chased"),
        ("possible_robbery", "Robbery / Suspicious Taking"),
        ("possible_property_damage", "Property Damage"),
        ("accident", "Accident Detection"),
        ("vehicle_collision", "Vehicle Collision"),
        ("vehicle_tampering", "Possible Vehicle Theft / Tampering"),
        ("running_restricted_area", "Running in Restricted Area"),
        ("emergency", "Emergency Situation"),
    ]
    SEVERITIES = [
        ("LOW", "Low"),
        ("MEDIUM", "Medium"),
        ("HIGH", "High"),
        ("CRITICAL", "Critical"),
    ]
    camera = models.ForeignKey(Camera, null=True, blank=True, on_delete=models.SET_NULL)
    video = models.ForeignKey(VideoAnalysis, null=True, blank=True, on_delete=models.CASCADE)
    source = models.CharField(max_length=20, default="LIVE_CAMERA")
    location = models.CharField(max_length=100, blank=True)
    zone = models.CharField(max_length=100, blank=True)
    video_time_seconds = models.FloatField(null=True, blank=True)
    event_type = models.CharField(max_length=80, choices=EVENT_TYPES)
    severity = models.CharField(max_length=20, choices=SEVERITIES, default="LOW")
    confidence = models.FloatField(default=0)
    track_id = models.IntegerField(null=True, blank=True)
    description = models.TextField()
    snapshot = models.FileField(upload_to="events/", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

class Alert(models.Model):
    STATUS = [
        ("ACTIVE", "Active"),
        ("ACKNOWLEDGED", "Acknowledged"),
        ("RESOLVED", "Resolved"),
    ]
    event = models.ForeignKey(DetectionEvent, on_delete=models.CASCADE)
    alert_type = models.CharField(max_length=50, default="SIREN")
    status = models.CharField(max_length=20, choices=STATUS, default="ACTIVE")
    triggered_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
