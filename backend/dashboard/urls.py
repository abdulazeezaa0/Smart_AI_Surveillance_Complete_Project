from django.urls import path
from .views import dashboard, health_api, upload_video, video_analysis_status, camera_feed

urlpatterns = [
    path("", dashboard, name="dashboard"),
    path("camera/feed/", camera_feed, name="camera_feed"),
    path("api/health/", health_api, name="health_api"),
    path("api/video-analysis/upload/", upload_video, name="upload_video"),
    path("api/video-analysis/<int:analysis_id>/", video_analysis_status, name="video_analysis_status"),
]
