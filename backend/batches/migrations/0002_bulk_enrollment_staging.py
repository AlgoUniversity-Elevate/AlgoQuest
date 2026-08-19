# Generated migration for BulkEnrollmentJob and BulkEnrollmentRow

import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("batches", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="BulkEnrollmentJob",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("enrolled_count", models.IntegerField(default=0)),
                ("skipped_count", models.IntegerField(default=0)),
                ("failed_count", models.IntegerField(default=0)),
                ("is_imported", models.BooleanField(default=False)),
                (
                    "created_by",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="bulk_enrollment_jobs",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "verbose_name": "Bulk Enrollment Job",
                "verbose_name_plural": "Bulk Enrollment Jobs",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="BulkEnrollmentRow",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("row_number", models.IntegerField()),
                ("user_email", models.CharField(max_length=254)),
                ("batch_name", models.CharField(max_length=200)),
                ("assigned_by_email", models.CharField(max_length=254)),
                ("notes", models.TextField(blank=True)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("valid", "Valid"),
                            ("error", "Error"),
                            ("skipped", "Skipped"),
                        ],
                        max_length=10,
                    ),
                ),
                ("message", models.CharField(max_length=500)),
                (
                    "job",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="rows",
                        to="batches.bulkenrollmentjob",
                    ),
                ),
            ],
            options={
                "verbose_name": "Bulk Enrollment Row",
                "verbose_name_plural": "Bulk Enrollment Rows",
                "ordering": ["row_number"],
            },
        ),
    ]
