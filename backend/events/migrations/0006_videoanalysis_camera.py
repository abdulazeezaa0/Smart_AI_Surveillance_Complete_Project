from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("events", "0005_remove_default_cameras")]

    operations = [
        migrations.AddField(
            model_name="videoanalysis",
            name="camera",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to="events.camera"),
        ),
    ]