from django.db import migrations


def remap_cloudflare_to_stream(apps, schema_editor):
    Video = apps.get_model('curriculum', 'Video')
    Video.objects.filter(provider='cloudflare').update(provider='stream')


def remap_stream_to_cloudflare(apps, schema_editor):
    Video = apps.get_model('curriculum', 'Video')
    Video.objects.filter(provider='stream').update(provider='cloudflare')


class Migration(migrations.Migration):

    dependencies = [
        ('curriculum', '0014_alter_video_provider'),
    ]

    operations = [
        migrations.RunPython(remap_cloudflare_to_stream, remap_stream_to_cloudflare),
    ]
