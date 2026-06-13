from django.db import migrations, models
class Migration(migrations.Migration):
    """
    These four columns already exist in the database (added outside of
    Django migrations). This migration updates Django's migration *state*
    to match the real schema — no SQL is executed — so that:
      1. get_or_create / create operations succeed (no more NOT NULL errors)
      2. `manage.py migrate` and `makemigrations` stay clean
    """
    dependencies = [
        ('progress', '0001_initial'),
    ]
    operations = [
        migrations.SeparateDatabaseAndState(
            # No database operations — columns already exist
            database_operations=[],
            # Tell Django's migration state that these fields now exist
            state_operations=[
                migrations.AddField(
                    model_name='lessonprogress',
                    name='video_completed',
                    field=models.BooleanField(default=False),
                ),
                migrations.AddField(
                    model_name='lessonprogress',
                    name='notes_completed',
                    field=models.BooleanField(default=False),
                ),
                migrations.AddField(
                    model_name='lessonprogress',
                    name='mcq_completed',
                    field=models.BooleanField(default=False),
                ),
                migrations.AddField(
                    model_name='lessonprogress',
                    name='assignment_completed',
                    field=models.BooleanField(default=False),
                ),
            ],
        ),
    ]
