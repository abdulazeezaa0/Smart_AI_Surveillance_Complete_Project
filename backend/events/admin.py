from django.contrib import admin
from .models import Camera, DetectionEvent, Alert, VideoAnalysis


@admin.register(Camera)
class CameraAdmin(admin.ModelAdmin):
	list_display = ("name", "location", "source", "status", "created_at")
	list_filter = ("status", "location")
	search_fields = ("name", "location", "source")
	ordering = ("name",)


admin.site.register(DetectionEvent)
admin.site.register(Alert)
admin.site.register(VideoAnalysis)
