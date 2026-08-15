
import hashlib
import hmac
import logging
import time

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


class CloudflareStreamError(Exception):
    pass


class CloudflareStreamNotConfigured(CloudflareStreamError):
    pass


def _require_config():
    if not (settings.CLOUDFLARE_ACCOUNT_ID and settings.CLOUDFLARE_STREAM_API_TOKEN):
        raise CloudflareStreamNotConfigured(
            'CLOUDFLARE_ACCOUNT_ID / CLOUDFLARE_STREAM_API_TOKEN are not set.'
        )


def _api_base():
    return f'https://api.cloudflare.com/client/v4/accounts/{settings.CLOUDFLARE_ACCOUNT_ID}/stream'


def _headers():
    return {'Authorization': f'Bearer {settings.CLOUDFLARE_STREAM_API_TOKEN}'}


def _raise_for_api_error(payload):
    if not payload.get('success'):
        raise CloudflareStreamError(payload.get('errors'))


def upload_video_file(file_obj, filename, meta=None):

    _require_config()
    file_obj.seek(0)
    files = {'file': (filename, file_obj)}
    data = {'meta': _json_dumps(meta)} if meta else {}
    resp = requests.post(_api_base(), headers=_headers(), files=files, data=data, timeout=900)
    resp.raise_for_status()
    payload = resp.json()
    _raise_for_api_error(payload)
    return payload['result']['uid']


def get_video_status(stream_uid):
    _require_config()
    resp = requests.get(f'{_api_base()}/{stream_uid}', headers=_headers(), timeout=30)
    resp.raise_for_status()
    payload = resp.json()
    _raise_for_api_error(payload)
    return payload['result']


def delete_video(stream_uid):
    _require_config()
    resp = requests.delete(f'{_api_base()}/{stream_uid}', headers=_headers(), timeout=30)
    resp.raise_for_status()


def verify_webhook_signature(raw_body: bytes, signature_header: str) -> bool:

    secret = settings.CLOUDFLARE_STREAM_WEBHOOK_SECRET
    if not secret or not signature_header:
        return False
    parts = dict(
        item.split('=', 1) for item in signature_header.split(',') if '=' in item
    )
    timestamp = parts.get('time')
    signature = parts.get('sig1')
    if not timestamp or not signature:
        return False
    signed_payload = f'{timestamp}.'.encode() + raw_body
    expected = hmac.new(secret.encode(), signed_payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def build_signed_playback_url(stream_uid, ttl_seconds=None):
    """Mints a short-lived signed HLS manifest URL for a Stream video.
    """
    ttl_seconds = ttl_seconds or settings.CLOUDFLARE_STREAM_SIGNED_URL_TTL_SECONDS
    subdomain = settings.CLOUDFLARE_STREAM_CUSTOMER_SUBDOMAIN

    if not settings.CLOUDFLARE_STREAM_SIGNING_KEY_ID or not settings.CLOUDFLARE_STREAM_SIGNING_KEY_PEM:
        logger.warning(
            'Cloudflare Stream signing key not configured — serving an unsigned playback URL for %s',
            stream_uid,
        )
        return f'https://customer-{subdomain}.cloudflarestream.com/{stream_uid}/manifest/video.m3u8'

    import jwt  

    now = int(time.time())
    payload = {
        'sub': stream_uid,
        'kid': settings.CLOUDFLARE_STREAM_SIGNING_KEY_ID,
        'exp': now + ttl_seconds,
        'nbf': now,
    }
    token = jwt.encode(
        payload,
        settings.CLOUDFLARE_STREAM_SIGNING_KEY_PEM,
        algorithm='RS256',
        headers={'kid': settings.CLOUDFLARE_STREAM_SIGNING_KEY_ID},
    )
    return f'https://customer-{subdomain}.cloudflarestream.com/{token}/manifest/video.m3u8'


def _json_dumps(value):
    import json
    return json.dumps(value)
