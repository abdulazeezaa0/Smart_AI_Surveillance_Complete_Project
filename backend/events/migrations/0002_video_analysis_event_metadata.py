from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("events", "0001_initial")]

    operations = [
        migrations.CreateModel(
            name="VideoAnalysis",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("video", models.FileField(upload_to="uploads/videos/")),
                ("analyzed_video", models.FileField(blank=True, null=True, upload_to="analysis/videos/")),
                ("location", models.CharField(choices=[("Main Entrance", "Main Entrance"), ("Parking Area", "Parking Area"), ("Corridor", "Corridor"), ("Storage Area", "Storage Area")], default="Main Entrance", max_length=100)),
                ("zone", models.CharField(default="General", max_length=100)),
                ("status", models.CharField(choices=[("QUEUED", "Queued"), ("PROCESSING", "Processing"), ("COMPLETED", "Completed"), ("FAILED", "Failed")], default="QUEUED", max_length=20)),
                ("progress", models.PositiveSmallIntegerField(default=0)),
                ("duration_seconds", models.FloatField(default=0)),
                ("persons_detected", models.PositiveIntegerField(default=0)),
                ("dangerous_events", models.PositiveIntegerField(default=0)),
                ("falls_detected", models.PositiveIntegerField(default=0)),
                ("fire_smoke_detections", models.PositiveIntegerField(default=0)),
                ("restricted_violations", models.PositiveIntegerField(default=0)),
                ("first_detection_seconds", models.FloatField(blank=True, null=True)),
                ("last_detection_seconds", models.FloatField(blank=True, null=True)),
                ("overall_result", models.CharField(default="No dangerous events", max_length=100)),
                ("error_message", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
        ),
        migrations.AddField(model_name="detectionevent", name="source", field=models.CharField(default="LIVE_CAMERA", max_length=20)),
        migrations.AddField(model_name="detectionevent", name="location", field=models.CharField(blank=True, max_length=100)),
        migrations.AddField(model_name="detectionevent", name="zone", field=models.CharField(blank=True, max_length=100)),
        migrations.AddField(model_name="detectionevent", name="video_time_seconds", field=models.FloatField(blank=True, null=True)),
        migrations.AddField(model_name="detectionevent", name="video", field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, to="events.videoanalysis")),
    ]