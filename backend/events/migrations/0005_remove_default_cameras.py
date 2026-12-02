from django.db import migrations


def remove_default_cameras(apps, schema_editor):
    Camera = apps.get_model("events", "Camera")
    Camera.objects.filter(name__in=[f"Camera {number}" for number in range(1, 10)]).delete()


class Migration(migrations.Migration):
    dependencies = [("events", "0004_seed_default_cameras")]

    operations = [migrations.RunPython(remove_default_cameras, migrations.RunPython.noop)]