
import logging

from django.conf import settings

logger = logging.getLogger(__name__)


class CloudflareR2NotConfigured(Exception):
    pass


def _require_config():
    if not (settings.CLOUDFLARE_R2_BUCKET and settings.CLOUDFLARE_R2_ACCESS_KEY_ID):
        raise CloudflareR2NotConfigured(
            'CLOUDFLARE_R2_BUCKET / CLOUDFLARE_R2_ACCESS_KEY_ID are not set.'
        )


def get_r2_client():
    """A boto3 S3 client pointed at the R2 endpoint (R2 is S3-API-compatible)."""
    _require_config()
    import boto3
    from botocore.client import Config

    return boto3.client(
        's3',
        endpoint_url=settings.CLOUDFLARE_R2_ENDPOINT,
        aws_access_key_id=settings.CLOUDFLARE_R2_ACCESS_KEY_ID,
        aws_secret_access_key=settings.CLOUDFLARE_R2_SECRET_ACCESS_KEY,
        config=Config(signature_version='s3v4'),
        region_name='auto',
    )


def presigned_get_url(object_key, ttl_seconds=None):

    ttl_seconds = ttl_seconds or settings.CLOUDFLARE_R2_PRESIGNED_URL_TTL_SECONDS
    client = get_r2_client()
    return client.generate_presigned_url(
        'get_object',
        Params={'Bucket': settings.CLOUDFLARE_R2_BUCKET, 'Key': object_key},
        ExpiresIn=ttl_seconds,
    )


def upload_file(local_path, object_key, extra_args=None):
    _require_config()
    client = get_r2_client()
    client.upload_file(local_path, settings.CLOUDFLARE_R2_BUCKET, object_key, ExtraArgs=extra_args or {})


def public_cdn_url(object_key):

    domain = settings.CLOUDFLARE_R2_PUBLIC_CDN_DOMAIN
    if not domain:
        return ''
    return f'https://{domain}/{object_key}'
