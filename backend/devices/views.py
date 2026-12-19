# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import logging
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import signing
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken as SimpleJWTAccessToken

from analytics import events, track

from .models import Device, DeviceAuditLog, DeviceTransferRequest
from .models import RefreshToken as DeviceRefreshToken
from .models import generate_opaque_token, hash_token
from .serializers import DeviceTransferRequestSerializer

logger = logging.getLogger(__name__)

User = get_user_model()

TRANSFER_TICKET_SALT = 'device-transfer'


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_sessions(request):
    """List the caller's currently active device sessions without exposing tokens."""
    devices = Device.objects.filter(user=request.user, status='active').order_by('-last_seen_at')
    return Response({'sessions': [{
        'id': d.id,
        'device': d.platform or 'Device',
        'userAgent': d.user_agent,
        'lastSeenAt': d.last_seen_at,
        'createdAt': d.first_seen_at,
        'active': True,
    } for d in devices]})


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def revoke_session(request, device_id):
    device = Device.objects.filter(user=request.user, id=device_id, status='active').first()
    if device is None:
        return Response({'error': 'Session not found.'}, status=status.HTTP_404_NOT_FOUND)
    now = timezone.now()
    DeviceRefreshToken.objects.filter(user=request.user, device=device, revoked_at__isnull=True).update(revoked_at=now)
    device.status = 'deactivated'
    device.save(update_fields=['status'])
    _log_audit(request.user, 'session_revoked', device=device, request=request)
    return Response({'success': True})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def revoke_all_sessions(request):
    now = timezone.now()
    DeviceRefreshToken.objects.filter(user=request.user, revoked_at__isnull=True).update(revoked_at=now)
    Device.objects.filter(user=request.user, status='active').update(status='deactivated')
    _log_audit(request.user, 'sessions_revoked', request=request)
    return Response({'success': True})


def _client_ip(request):
    """Same pattern as security.views._client_ip — first IP in X-Forwarded-For, else REMOTE_ADDR."""
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '')
    return forwarded.split(',')[0].strip() if forwarded else request.META.get('REMOTE_ADDR')


def _log_audit(user, event_type, device=None, request=None, metadata=None):
    DeviceAuditLog.objects.create(
        user=user,
        event_type=event_type,
        device=device,
        ip_address=_client_ip(request) if request else None,
        user_agent=request.META.get('HTTP_USER_AGENT', '') if request else '',
        metadata=metadata or {},
    )


def is_exempt_from_device_binding(user):
    return bool(user.is_staff or user.is_superuser)


def make_transfer_ticket(user, old_device):
    """Signed, short-lived ticket proving the holder just passed credential
    verification but was blocked by a device mismatch — lets them submit a
    Device Transfer Request without re-sending their password."""
    return signing.dumps(
        {'user_id': user.id, 'old_device_id': old_device.id if old_device else None},
        salt=TRANSFER_TICKET_SALT,
    )


def _unsign_transfer_ticket(ticket):
    """Returns the payload dict, or None if invalid/expired/tampered."""
    try:
        return signing.loads(
            ticket, salt=TRANSFER_TICKET_SALT, max_age=settings.DEVICE_TRANSFER_TICKET_MAX_AGE_SECONDS
        )
    except signing.BadSignature:
        return None


def check_device_for_login(user, device_uuid, fingerprint_hash, user_agent, platform, request):
    """Called from users.views login_view/verify_otp_view/signup_view right after
    credentials are verified. Returns (device_or_None, error_response_or_None).

    device_uuid is the hard gate; fingerprint_hash is logged as an advisory signal
    only and never blocks alone (browser/OS updates, timezone changes from travel,
    etc. would otherwise cause false lockouts).
    """
    if is_exempt_from_device_binding(user):
        return None, None

    if not device_uuid:
        return None, Response(
            {'error': 'device_uuid is required.', 'code': 'DEVICE_UUID_MISSING'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    active = Device.get_active_device(user)

    if active is None:
        device = Device.objects.create(
            user=user, device_uuid=device_uuid, fingerprint_hash=fingerprint_hash or '',
            user_agent=user_agent or '', platform=platform or '',
        )
        _log_audit(user, 'device_registered', device=device, request=request)
        return device, None

    if str(active.device_uuid) == str(device_uuid):
        if fingerprint_hash and active.fingerprint_hash and fingerprint_hash != active.fingerprint_hash:
            _log_audit(
                user, 'fingerprint_drift', device=active, request=request,
                metadata={'old_hash': active.fingerprint_hash, 'new_hash': fingerprint_hash},
            )
        active.fingerprint_hash = fingerprint_hash or active.fingerprint_hash
        active.user_agent = user_agent or active.user_agent
        active.save(update_fields=['fingerprint_hash', 'user_agent', 'last_seen_at'])
        return active, None

    # Mismatch.
    if settings.DEVICE_BINDING_SHADOW_MODE:
        # Rollout phase: log the mismatch for analysis, but don't block anyone yet.
        _log_audit(
            user, 'device_mismatch', device=active, request=request,
            metadata={'attempted_device_uuid': str(device_uuid), 'shadow_mode': True},
        )
        active.last_seen_at = timezone.now()
        active.save(update_fields=['last_seen_at'])
        return active, None

    _log_audit(
        user, 'device_mismatch', device=active, request=request,
        metadata={'attempted_device_uuid': str(device_uuid)},
    )
    has_pending = DeviceTransferRequest.objects.filter(user=user, status='pending').exists()
    track(events.DEVICE_LOGIN_BLOCKED, user=user, request=request, properties={'has_pending_transfer': has_pending})
    return None, Response(
        {
            'error': 'This account is already linked to a different device.',
            'code': 'DEVICE_MISMATCH',
            'support_email': settings.DEVICE_SUPPORT_EMAIL,
            'can_submit_transfer_request': not has_pending,
            'transfer_ticket': make_transfer_ticket(user, active),
        },
        status=status.HTTP_403_FORBIDDEN,
    )


def issue_tokens_for_device(user, device):
    """Mints a short-lived SimpleJWT access token + an opaque device-bound refresh
    token. Returns (access_token_str, raw_refresh_token_str, expires_at). The
    caller builds the Response and sets the cookie — this stays side-effect-free
    on any response object."""
    access = SimpleJWTAccessToken.for_user(user).access_token
    raw_refresh = generate_opaque_token()
    expires_at = timezone.now() + settings.DEVICE_REFRESH_TOKEN_LIFETIME
    DeviceRefreshToken.objects.create(
        user=user, device=device, token_hash=hash_token(raw_refresh), expires_at=expires_at,
    )
    return str(access), raw_refresh, expires_at


def set_refresh_cookie(response, raw_refresh):
    response.set_cookie(
        settings.DEVICE_REFRESH_COOKIE_NAME,
        raw_refresh,
        max_age=int(settings.DEVICE_REFRESH_TOKEN_LIFETIME.total_seconds()),
        httponly=True,
        secure=settings.DEVICE_REFRESH_COOKIE_SECURE,
        samesite=settings.DEVICE_REFRESH_COOKIE_SAMESITE,
        path='/api/auth',
    )


def clear_refresh_cookie(response):
    response.delete_cookie(settings.DEVICE_REFRESH_COOKIE_NAME, path='/api/auth')


def _revoke_token_chain(token_row):
    """Revoke every token in this token's rotation chain, plus — conservatively —
    every other still-valid token issued for the same device, as insurance against
    a chain-walk bug leaving a sibling token usable after a reuse signal."""
    seen = set()
    node = token_row
    while node is not None and node.id not in seen:
        seen.add(node.id)
        node = node.replaced_by
    DeviceRefreshToken.objects.filter(id__in=seen).update(revoked_at=timezone.now())
    if token_row.device_id:
        DeviceRefreshToken.objects.filter(
            device_id=token_row.device_id, revoked_at__isnull=True
        ).update(revoked_at=timezone.now())


def rotate_refresh_token(token_row, request):
    """Validates + rotates a presented refresh token. Returns one of:
    ('ok', access_token, raw_refresh) | ('reuse_detected', None, None) |
    ('expired', None, None) | ('device_inactive', None, None) |
    ('device_mismatch', None, None)
    """
    if token_row.revoked_at is not None or token_row.replaced_by_id is not None:
        _revoke_token_chain(token_row)
        if token_row.device_id:
            token_row.device.status = 'deactivated'
            token_row.device.save(update_fields=['status'])
        _log_audit(
            token_row.user, 'refresh_token_reused', device=token_row.device, request=request,
            metadata={'token_id': token_row.id},
        )
        return 'reuse_detected', None, None

    if not token_row.is_valid():
        return 'expired', None, None

    device = token_row.device
    if device is not None and device.status != 'active':
        return 'device_inactive', None, None

    if device is not None:
        body_device_uuid = request.data.get('device_uuid')
        if body_device_uuid and str(device.device_uuid) != str(body_device_uuid):
            _log_audit(
                token_row.user, 'device_mismatch', device=device, request=request,
                metadata={'context': 'refresh', 'attempted_device_uuid': body_device_uuid},
            )
            return 'device_mismatch', None, None
        device.last_seen_at = timezone.now()
        device.save(update_fields=['last_seen_at'])

    new_access, new_raw_refresh, _expires_at = issue_tokens_for_device(token_row.user, device)
    new_token_row = DeviceRefreshToken.objects.get(token_hash=hash_token(new_raw_refresh))
    token_row.revoked_at = timezone.now()
    token_row.replaced_by = new_token_row
    token_row.save(update_fields=['revoked_at', 'replaced_by'])

    _log_audit(token_row.user, 'refresh_success', device=device, request=request)
    return 'ok', new_access, new_raw_refresh


@api_view(['POST'])
@permission_classes([AllowAny])
def submit_transfer_request(request):
    """POST /api/devices/transfer-requests
    Body: { transfer_ticket, reason, device_uuid, fingerprint_hash }
    Authenticated via the signed ticket issued alongside a DEVICE_MISMATCH error —
    no Bearer token or password re-entry needed."""
    serializer = DeviceTransferRequestSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

    payload = _unsign_transfer_ticket(serializer.validated_data['transfer_ticket'])
    if payload is None:
        return Response(
            {'error': 'Your request expired. Please try logging in again to get a new one.',
             'code': 'TRANSFER_TICKET_INVALID'},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    user = User.objects.filter(id=payload['user_id']).first()
    if user is None:
        return Response({'error': 'TRANSFER_TICKET_INVALID'}, status=status.HTTP_401_UNAUTHORIZED)

    if DeviceTransferRequest.objects.filter(user=user, status='pending').exists():
        return Response(
            {'error': 'You already have a pending transfer request.', 'code': 'TRANSFER_PENDING'},
            status=status.HTTP_409_CONFLICT,
        )

    cutoff = timezone.now() - timedelta(days=30)
    approved_count = DeviceTransferRequest.objects.filter(
        user=user, status='approved', reviewed_at__gte=cutoff
    ).count()
    if approved_count >= settings.DEVICE_TRANSFER_MAX_APPROVED_PER_30_DAYS:
        return Response(
            {
                'error': (
                    f'You have reached the limit of {settings.DEVICE_TRANSFER_MAX_APPROVED_PER_30_DAYS} '
                    'device transfers in the last 30 days. Please email '
                    f'{settings.DEVICE_SUPPORT_EMAIL} for a manual review.'
                ),
                'code': 'TRANSFER_LIMIT_REACHED',
                'support_email': settings.DEVICE_SUPPORT_EMAIL,
            },
            status=status.HTTP_409_CONFLICT,
        )

    old_device_id = payload.get('old_device_id')
    old_device = Device.objects.filter(id=old_device_id).first() if old_device_id else None

    transfer_request = DeviceTransferRequest.objects.create(
        user=user,
        old_device=old_device,
        requested_device_uuid=serializer.validated_data['device_uuid'],
        requested_fingerprint_hash=serializer.validated_data.get('fingerprint_hash', ''),
        requested_user_agent=request.META.get('HTTP_USER_AGENT', ''),
        reason=serializer.validated_data['reason'],
    )
    _log_audit(
        user, 'transfer_submitted', device=old_device, request=request,
        metadata={'transfer_request_id': transfer_request.id},
    )

    track(events.DEVICE_TRANSFER_REQUESTED, user=user, request=request, properties={'transfer_request_id': transfer_request.id})
    return Response(
        {'message': 'Request submitted. Our team will review it shortly.'},
        status=status.HTTP_201_CREATED,
    )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_transfer_requests(request):
    """GET /api/devices/transfer-requests/mine — for an already-authenticated user
    checking the status of their own past/pending requests."""
    qs = DeviceTransferRequest.objects.filter(user=request.user).order_by('-created_at')[:10]
    return Response({
        'requests': [
            {
                'id': r.id,
                'status': r.status,
                'reason': r.reason,
                'created_at': r.created_at.isoformat(),
                'reviewed_at': r.reviewed_at.isoformat() if r.reviewed_at else None,
            }
            for r in qs
        ]
    })
