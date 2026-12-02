import os
import sys
import time
import json
from pathlib import Path
import django

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.test import RequestFactory
from events.models import Camera, VideoAnalysis
from dashboard.views import dashboard, upload_video, video_analysis_status
from tests.create_test_video import create_valid_test_video

def test_multi_camera_upload():
    print("Testing Multi-Camera Video Upload and Preservation...")
    factory = RequestFactory()

    project_root = Path(__file__).resolve().parents[1]
    sample_video_path = project_root / "test_valid.mp4"
    if not sample_video_path.exists():
        create_valid_test_video(str(sample_video_path))

    # Initialize dashboard view (seeds 4 default cameras)
    dash_req = factory.get("/")
    dashboard(dash_req)

    cameras = list(Camera.objects.order_by("id"))
    print(f"Total Cameras in System: {len(cameras)}")
    assert len(cameras) >= 2, "Expected at least 2 cameras"

    # Upload video to Camera 1
    cam1 = cameras[0]
    with open(sample_video_path, "rb") as vf1:
        req1 = factory.post("/api/video-analysis/upload/", {"camera": cam1.id, "zone": "Zone1", "video": vf1})
        resp1 = upload_video(req1)
    assert resp1.status_code == 202
    data1 = json.loads(resp1.content.decode("utf-8"))

    # Upload video to Camera 2
    cam2 = cameras[1]
    with open(sample_video_path, "rb") as vf2:
        req2 = factory.post("/api/video-analysis/upload/", {"camera": cam2.id, "zone": "Zone2", "video": vf2})
        resp2 = upload_video(req2)
    assert resp2.status_code == 202
    data2 = json.loads(resp2.content.decode("utf-8"))

    # Verify dashboard returns videos for BOTH cameras
    dash_resp = dashboard(dash_req)
    assert dash_resp.status_code == 200
    
    video_cam1 = VideoAnalysis.objects.filter(camera=cam1).order_by("-created_at").first()
    video_cam2 = VideoAnalysis.objects.filter(camera=cam2).order_by("-created_at").first()

    assert video_cam1 is not None, "Camera 1 video was lost!"
    assert video_cam2 is not None, "Camera 2 video was lost!"
    
    print(f"Cam 1 ({cam1.name}) video ID: {video_cam1.id}")
    print(f"Cam 2 ({cam2.name}) video ID: {video_cam2.id}")
    print("SUCCESS: Each camera retains its uploaded video without disappearing!")

if __name__ == "__main__":
    test_multi_camera_upload()
