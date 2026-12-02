import os
import sys
import time
from pathlib import Path
import django

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.test import RequestFactory
from events.models import Camera, VideoAnalysis
from dashboard.views import upload_video, video_analysis_status
from tests.create_test_video import create_valid_test_video

def test_real_video_upload_flow():
    print("Testing Real Video Upload Flow...")
    project_root = Path(__file__).resolve().parents[1]
    sample_video_path = project_root / "test_valid.mp4"
    
    if not sample_video_path.exists():
        create_valid_test_video(str(sample_video_path))

    factory = RequestFactory()
    with open(sample_video_path, "rb") as vf:
        request = factory.post("/api/video-analysis/upload/", {"camera": "", "zone": "Entrance", "video": vf})
        response = upload_video(request)

    print("Upload Response Status Code:", response.status_code)
    assert response.status_code == 202

    import json
    data = json.loads(response.content.decode("utf-8"))
    analysis_id = data["id"]
    status_url = data["status_url"]
    print(f"Uploaded Video Analysis ID: {analysis_id}")

    for _ in range(25):
        time.sleep(1)
        status_request = factory.get(status_url)
        status_response = video_analysis_status(status_request, analysis_id)
        status_data = json.loads(status_response.content.decode("utf-8"))
        print(f"Status: {status_data['status']} | Progress: {status_data['progress']}% | Error: {status_data.get('error', '')}")
        if status_data["status"] in ["COMPLETED", "FAILED"]:
            break

    assert status_data["status"] == "COMPLETED", f"Expected COMPLETED status, got {status_data['status']} with error: {status_data.get('error')}"
    print("SUCCESS: Real video processed completely without any errors!")

if __name__ == "__main__":
    test_real_video_upload_flow()
