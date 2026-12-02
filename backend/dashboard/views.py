import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import urllib.request
from django.http import JsonResponse, StreamingHttpResponse
from django.db.models import Q
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_POST
from events.models import Camera, DetectionEvent, Alert, VideoAnalysis


def dashboard(request):
    host = request.get_host().split(":", 1)[0]
    if host == "testserver":
        host = "127.0.0.1"

    if Camera.objects.count() == 0:
        Camera.objects.create(name="Main Entrance Camera", location="Main Entrance", source="0", status="ONLINE")
        Camera.objects.create(name="Parking Camera", location="Parking Area", source="1", status="ONLINE")
        Camera.objects.create(name="Corridor Camera", location="Corridor", source="2", status="ONLINE")
        Camera.objects.create(name="Storage Camera", location="Storage Area", source="3", status="ONLINE")

    cameras = list(Camera.objects.order_by("id"))
    critical_events = DetectionEvent.objects.filter(severity__in=["HIGH", "CRITICAL"])
    locations = [{
        "id": camera.id,
        "name": camera.name,
        "location": camera.location,
        "alert": critical_events.filter(Q(camera=camera) | Q(video__camera=camera)).exists(),
        "video": (
            VideoAnalysis.objects.filter(camera=camera, status="COMPLETED").order_by("-created_at").first()
            or VideoAnalysis.objects.filter(camera=camera).order_by("-created_at").first()
        ),
    } for camera in cameras]

    all_completed = VideoAnalysis.objects.filter(status="COMPLETED").order_by("-created_at")
    featured_analysis = (
        all_completed.filter(dangerous_events__gt=0).first()
        or all_completed.first()
        or VideoAnalysis.objects.order_by("-created_at").first()
    )

    past_videos = list(VideoAnalysis.objects.order_by("-created_at")[:24])
    for pv in past_videos:
        pv.filename = Path(pv.video.name).name if pv.video else f"Video #{pv.id}"
        pv.event_count = DetectionEvent.objects.filter(video=pv).count()

    context = {
        "camera_count": len(cameras),
        "event_count": DetectionEvent.objects.count(),
        "alert_count": Alert.objects.count(),
        "critical_count": DetectionEvent.objects.filter(severity__in=["HIGH", "CRITICAL"]).count(),
        "recent_events": DetectionEvent.objects.order_by("-created_at")[:8],
        "camera_stream_url": "/camera/feed/",
        "direct_stream_url": f"{request.scheme}://{host}:8001/camera/feed/",
        "locations": locations,
        "cameras": Camera.objects.order_by("id"),
        "latest_analysis": featured_analysis,
        "past_videos": past_videos,
        "active_alerts": DetectionEvent.objects.filter(severity__in=["HIGH", "CRITICAL"]).order_by("-created_at")[:8],
    }
    return render(request, "dashboard.html", context)


def camera_feed(request):
    def stream_generator():
        stream_url = "http://127.0.0.1:8001/camera/feed/"
        try:
            upstream = urllib.request.urlopen(stream_url, timeout=5)
            while True:
                chunk = upstream.read(4096)
                if not chunk:
                    break
                yield chunk
        except Exception:
            return

    response = StreamingHttpResponse(
        stream_generator(),
        content_type="multipart/x-mixed-replace; boundary=frame"
    )
    response["Cache-Control"] = "no-cache, private, no-store, must-revalidate"
    response["Access-Control-Allow-Origin"] = "*"
    return response


def health_api(request):
    return JsonResponse({
        "status": "online",
        "camera_count": Camera.objects.count(),
        "event_count": DetectionEvent.objects.count(),
    })


@require_POST
def upload_video(request):
    uploaded = request.FILES.get("video")
    allowed_extensions = {".mp4", ".avi", ".mov", ".mkv", ".webm", ".flv", ".wmv"}
    if uploaded is None:
        return JsonResponse({"error": "Choose a video file first."}, status=400)
    
    ext = Path(uploaded.name).suffix.lower()
    if ext not in allowed_extensions:
        return JsonResponse({"error": f"Invalid video format ({ext}). Please upload an MP4, AVI, MOV, MKV, or WEBM video."}, status=400)

    camera_id = request.POST.get("camera")
    camera = None
    if camera_id and str(camera_id).strip():
        camera = Camera.objects.filter(pk=camera_id).first()
    if camera is None:
        camera = Camera.objects.first()
    if camera is None:
        camera = Camera.objects.create(name="Default Camera", location="Main Entrance", source="0", status="ONLINE")

    location = request.POST.get("location") or (camera.location if camera else "Main Entrance")
    zone = request.POST.get("zone") or "General"

    analysis = VideoAnalysis.objects.create(
        video=uploaded,
        camera=camera,
        location=location,
        zone=zone,
    )
    from ai.video_analysis import VideoAnalyzer
    VideoAnalyzer(analysis).start()
    return JsonResponse({"id": analysis.id, "status_url": f"/api/video-analysis/{analysis.id}/"}, status=202)


@require_GET
def video_analysis_status(request, analysis_id):
    try:
        analysis = VideoAnalysis.objects.get(pk=analysis_id)
    except VideoAnalysis.DoesNotExist:
        return JsonResponse({"error": "Analysis not found."}, status=404)
    events = DetectionEvent.objects.filter(video=analysis).order_by("video_time_seconds")
    camera_alert = events.filter(severity__in=["HIGH", "CRITICAL"]).exists()

    analyzed_url = ""
    if analysis.analyzed_video:
        try:
            analyzed_url = analysis.analyzed_video.url
        except Exception:
            analyzed_url = ""
    elif analysis.video:
        try:
            analyzed_url = analysis.video.url
        except Exception:
            analyzed_url = ""

    return JsonResponse({
        "id": analysis.id,
        "status": analysis.status,
        "progress": analysis.progress,
        "error": analysis.error_message or "",
        "video_name": Path(analysis.video.name).name if analysis.video else "Uploaded Video",
        "analyzed_video_url": analyzed_url,
        "location": analysis.location,
        "camera_id": analysis.camera.id if analysis.camera else None,
        "camera": analysis.camera.name if analysis.camera else "Default Camera",
        "camera_location": analysis.camera.location if analysis.camera else analysis.location,
        "camera_alert": camera_alert,
        "zone": analysis.zone,
        "duration_seconds": analysis.duration_seconds,
        "persons_detected": analysis.persons_detected,
        "dangerous_events": analysis.dangerous_events,
        "falls_detected": analysis.falls_detected,
        "fire_smoke_detections": analysis.fire_smoke_detections,
        "restricted_violations": analysis.restricted_violations,
        "first_detection_seconds": analysis.first_detection_seconds,
        "last_detection_seconds": analysis.last_detection_seconds,
        "overall_result": analysis.overall_result,
        "events": [{
            "id": event.id,
            "type": event.get_event_type_display(),
            "severity": event.severity,
            "confidence": event.confidence,
            "source": event.source,
            "location": event.location or analysis.location,
            "zone": event.zone or analysis.zone,
            "time": event.video_time_seconds or 0,
            "detected_at": event.created_at.isoformat(),
            "description": event.description,
        } for event in events],
    })

