from django.test import TestCase
from django.urls import reverse

from events.models import Camera


class DashboardCameraTests(TestCase):
    def test_dashboard_contains_live_camera_stream(self):
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "camera-stream")
        self.assertContains(response, "http://127.0.0.1:8001/camera/feed/")

    def test_admin_camera_appears_in_location_strip(self):
        Camera.objects.create(name="Parking Camera", location="Parking Area", source="2", status="ONLINE")

        response = self.client.get(reverse("dashboard"))

        self.assertContains(response, "Parking Camera")
        self.assertContains(response, "Parking Area")
