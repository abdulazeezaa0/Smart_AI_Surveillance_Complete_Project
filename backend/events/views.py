from django.http import JsonResponse
from django.shortcuts import render
from .models import DetectionEvent

def event_list(request):
    events = DetectionEvent.objects.order_by("-created_at")[:100]
    return render(request, "events.html", {"events": events})

def event_api(request):
    events = DetectionEvent.objects.order_by("-created_at")[:50]
    data = [{
        "id": e.id,
        "type": e.get_event_type_display(),
        "severity": e.severity,
        "confidence": e.confidence,
        "track_id": e.track_id,
        "description": e.description,
        "source": e.source,
        "location": e.location,
        "zone": e.zone,
        "video_time_seconds": e.video_time_seconds,
        "created_at": e.created_at.strftime("%Y-%m-%d %H:%M:%S"),
    } for e in events]
    return JsonResponse({"events": data})
