# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("progress", "0004_merge_0003_bookmarkedlesson_0003_recentlyviewedlesson"),
    ]

    operations = [
        migrations.AddField(
            model_name="lessonprogress",
            name="watch_position_seconds",
            field=models.FloatField(default=0),
        ),
    ]
