# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.core.validators import FileExtensionValidator
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('curriculum', '0021_merge_20260930_1923')]

    operations = [
        migrations.AddField(
            model_name='video', name='transcript_file',
            field=models.FileField(blank=True, upload_to='transcripts/',
                validators=[FileExtensionValidator(['vtt'])],
                help_text='Optional WebVTT (.vtt) captions for this video.'),
        ),
        migrations.AddField(
            model_name='video', name='transcript_vtt',
            field=models.TextField(blank=True, default='', editable=False),
        ),
        migrations.AddField(
            model_name='video', name='transcript_status',
            field=models.CharField(max_length=16, default='pending', editable=False,
                choices=[(value, value.title()) for value in
                         ('pending', 'processing', 'ready', 'unavailable', 'failed')]),
        ),
        migrations.AddField(
            model_name='video', name='transcript_started_at',
            field=models.DateTimeField(null=True, blank=True, editable=False),
        ),
    ]
