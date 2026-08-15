
import logging
import os
import shutil
import subprocess
import tempfile

from celery import shared_task
from django.conf import settings

logger = logging.getLogger(__name__)

HLS_RENDITIONS = [
    {'name': '480p', 'scale': '854:480', 'v_bitrate_kbps': 1400, 'a_bitrate': '128k'},
    {'name': '720p', 'scale': '1280:720', 'v_bitrate_kbps': 2800, 'a_bitrate': '128k'},
    {'name': '1080p', 'scale': '1920:1080', 'v_bitrate_kbps': 5000, 'a_bitrate': '192k'},
]


def _mark_status(video_id, **fields):

    from .models import Video
    Video.objects.filter(pk=video_id).update(**fields)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def sync_video_to_stream(self, video_id):

    from .models import Video
    from .services import cloudflare_stream

    try:
        video = Video.objects.get(pk=video_id)
    except Video.DoesNotExist:
        logger.warning('sync_video_to_stream: video %s no longer exists', video_id)
        return

    if not video.video_file:
        _mark_status(video_id, upload_status='failed')
        return

    _mark_status(video_id, upload_status='processing')
    try:
        video.video_file.open('rb')
        try:
            stream_uid = cloudflare_stream.upload_video_file(
                video.video_file,
                os.path.basename(video.video_file.name),
                meta={'lesson_id': str(video.lesson_id), 'video_id': str(video_id)},
            )
        finally:
            video.video_file.close()

        _mark_status(
            video_id,
            provider_video_id=stream_uid,
            storage_meta={'stream_uid': stream_uid},
        )
        logger.info('Uploaded video %s to Cloudflare Stream as %s (awaiting ready webhook)', video_id, stream_uid)
    except Exception as exc:
        logger.exception('Cloudflare Stream upload failed for video %s', video_id)
        _mark_status(video_id, upload_status='failed')
        raise self.retry(exc=exc)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def transcode_video_to_r2(self, video_id):
    """ffmpeg -> multi-bitrate HLS -> upload renditions + thumbnail to R2."""
    from .models import Video
    from .services import cloudflare_r2

    try:
        video = Video.objects.get(pk=video_id)
    except Video.DoesNotExist:
        logger.warning('transcode_video_to_r2: video %s no longer exists', video_id)
        return

    if not video.video_file:
        _mark_status(video_id, upload_status='failed')
        return

    _mark_status(video_id, upload_status='processing')
    workdir = tempfile.mkdtemp(prefix=f'video_{video_id}_')
    try:
        raw_path = os.path.join(workdir, 'source.mp4')
        video.video_file.open('rb')
        try:
            with open(raw_path, 'wb') as fh:
                shutil.copyfileobj(video.video_file, fh)
        finally:
            video.video_file.close()

        bucket = settings.CLOUDFLARE_R2_BUCKET
        raw_key = f'videos/{video_id}/raw/source.mp4'
        cloudflare_r2.upload_file(raw_path, raw_key)

        rendition_keys = []
        master_lines = ['#EXTM3U', '#EXT-X-VERSION:3']

        for rendition in HLS_RENDITIONS:
            name = rendition['name']
            out_dir = os.path.join(workdir, name)
            os.makedirs(out_dir, exist_ok=True)
            playlist_path = os.path.join(out_dir, 'playlist.m3u8')

            subprocess.run(
                [
                    'ffmpeg', '-y', '-i', raw_path,
                    '-vf', f"scale={rendition['scale']}",
                    '-c:v', 'libx264', '-b:v', f"{rendition['v_bitrate_kbps']}k",
                    '-c:a', 'aac', '-b:a', rendition['a_bitrate'], '-ar', '48000',
                    '-f', 'hls', '-hls_time', '6', '-hls_playlist_type', 'vod',
                    '-hls_segment_filename', os.path.join(out_dir, 'segment_%03d.ts'),
                    playlist_path,
                ],
                check=True, capture_output=True,
            )

            for fname in sorted(os.listdir(out_dir)):
                key = f'videos/{video_id}/hls/{name}/{fname}'
                cloudflare_r2.upload_file(os.path.join(out_dir, fname), key)

            rendition_key = f'videos/{video_id}/hls/{name}/playlist.m3u8'
            rendition_keys.append(rendition_key)
            bandwidth = rendition['v_bitrate_kbps'] * 1000
            resolution = rendition['scale'].replace(':', 'x')
            master_lines.append(f'#EXT-X-STREAM-INF:BANDWIDTH={bandwidth},RESOLUTION={resolution}')
            master_lines.append(f'{name}/playlist.m3u8')

        manifest_key = f'videos/{video_id}/hls/master.m3u8'
        master_path = os.path.join(workdir, 'master.m3u8')
        with open(master_path, 'w') as fh:
            fh.write('\n'.join(master_lines) + '\n')
        cloudflare_r2.upload_file(master_path, manifest_key)

        thumb_path = os.path.join(workdir, 'thumbnail.jpg')
        subprocess.run(
            ['ffmpeg', '-y', '-i', raw_path, '-ss', '00:00:01', '-frames:v', '1', thumb_path],
            check=True, capture_output=True,
        )
        thumb_key = f'videos/{video_id}/thumbnail.jpg'
        cloudflare_r2.upload_file(thumb_path, thumb_key, extra_args={'ACL': 'public-read', 'ContentType': 'image/jpeg'})

        _mark_status(
            video_id,
            upload_status='ready',
            storage_meta={
                'bucket': bucket,
                'raw_key': raw_key,
                'hls_manifest_key': manifest_key,
                'renditions': rendition_keys,
                'thumbnail_key': thumb_key,
            },
        )
        logger.info('R2 transcode complete for video %s', video_id)
    except subprocess.CalledProcessError as exc:
        logger.error('ffmpeg failed for video %s: %s', video_id, exc.stderr.decode(errors='replace') if exc.stderr else exc)
        _mark_status(video_id, upload_status='failed')
        raise self.retry(exc=exc)
    except Exception as exc:
        logger.exception('R2 transcode failed for video %s', video_id)
        _mark_status(video_id, upload_status='failed')
        raise self.retry(exc=exc)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
