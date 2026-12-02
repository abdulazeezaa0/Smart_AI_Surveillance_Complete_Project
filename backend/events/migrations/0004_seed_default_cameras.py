from django.db import migrations


DEFAULT_CAMERAS = [
    ("Camera 1", "Main Entrance"),
    ("Camera 2", "Parking Area"),
    ("Camera 3", "Corridor"),
    ("Camera 4", "Storage Area"),
    ("Camera 5", "Back Entrance"),
    ("Camera 6", "Loading Bay"),
    ("Camera 7", "Lobby"),
    ("Camera 8", "Server Room"),
    ("Camera 9", "Perimeter"),
]


def seed_cameras(apps, schema_editor):
    Camera = apps.get_model("events", "Camera")
    live_camera = Camera.objects.filter(name="Live Camera").first()
    if live_camera and not Camera.objects.filter(name="Camera 1").exists():
        live_camera.name = "Camera 1"
        live_camera.location = "Main Entrance"
        live_camera.save(update_fields=["name", "location"])

    for index, (name, location) in enumerate(DEFAULT_CAMERAS):
        camera, created = Camera.objects.get_or_create(
            name=name,
            defaults={"location": location, "source": str(index), "status": "OFFLINE"},
        )
        if not created and not camera.location:
            camera.location = location
            camera.save(update_fields=["location"])

class Migration(migrations.Migration):
    dependencies = [("events", "0003_alter_detectionevent_event_type")]

    operations = [migrations.RunPython(seed_cameras, migrations.RunPython.noop)]