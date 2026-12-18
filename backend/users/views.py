# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import logging
import uuid
from django.core.exceptions import ValidationError as DjangoValidationError
from .validators import BreachedPasswordValidator
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.core.mail import get_connection, send_mail
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response

from analytics import events, identify, track
from config.throttling import AuthRateThrottle, OtpRateThrottle
from devices.models import RefreshToken as DeviceRefreshToken
from devices.models import hash_token
from devices.views import (
    check_device_for_login,
    clear_refresh_cookie,
    is_exempt_from_device_binding,
    issue_tokens_for_device,
    rotate_refresh_token,
    set_refresh_cookie,
)
from devices.views import _log_audit as log_device_audit

from .models import (
    PasswordResetToken,
    LoginAttempt,
    LoginOTP,
    PasswordResetOTP,
    PASSWORD_RESET_SESSION_MINUTES,
    MAX_LOGIN_ATTEMPTS,
    generate_otp_code,
    hash_otp_code,
)
from .serializers import (
    UserSerializer,
    SignupSerializer,
    LoginSerializer,
    RequestOTPSerializer,
    VerifyOTPSerializer,
)

logger = logging.getLogger(__name__)

User = get_user_model()


@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([AuthRateThrottle])
def signup_view(request):
    """Register a new user, register their device (always first-time — a brand
    new account can never have a mismatch), and return a JWT access token plus
    a device-bound refresh-token cookie."""
    serializer = SignupSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

    user = serializer.save()

    device = None
    if not is_exempt_from_device_binding(user):
        device, error_response = check_device_for_login(
            user,
            device_uuid=request.data.get('device_uuid'),
            fingerprint_hash=request.data.get('fingerprint_hash', ''),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            platform=request.data.get('platform', ''),
            request=request,
        )
        if error_response is not None:
            return error_response

    identify(user)
    track(events.USER_SIGNED_UP, user=user, request=request, properties={'has_phone': bool(user.phone)})
    access, raw_refresh, _expires_at = issue_tokens_for_device(user, device)
    response = Response(
        {'user': UserSerializer(user).data, 'token': access}, status=status.HTTP_201_CREATED
    )
    set_refresh_cookie(response, raw_refresh)
    return response


@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([AuthRateThrottle])
def login_view(request):
    """Login and return JWT token. Locks account after 5 failed attempts for 24 hours."""
    serializer = LoginSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

    email = serializer.validated_data['email'].lower()
    password = serializer.validated_data['password']

    attempt_record, _ = LoginAttempt.objects.get_or_create(email=email)

    if attempt_record.is_locked():
        locked_until = attempt_record.locked_until.strftime('%Y-%m-%d %H:%M UTC')
        return Response(
            {
                'error': (
                    'Account locked due to too many failed login attempts. '
                    f'Access is restricted until {locked_until}. '
                    'Please contact the team to unlock your account.'
                ),
                'locked': True,
                'locked_until': attempt_record.locked_until,
            },
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    user = authenticate(username=email, password=password)
    if user is None:
        try:
            user_obj = User.objects.get(email=email)
            user = authenticate(username=user_obj.username, password=password)
        except User.DoesNotExist:
            pass

    if user is not None:
        attempt_record.reset()

        device, error_response = check_device_for_login(
            user,
            device_uuid=request.data.get('device_uuid'),
            fingerprint_hash=request.data.get('fingerprint_hash', ''),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            platform=request.data.get('platform', ''),
            request=request,
        )
        if error_response is not None:
            return error_response

        log_device_audit(user, 'login_success', device=device, request=request)
        identify(user)
        track(events.USER_LOGGED_IN, user=user, request=request, properties={'method': 'password'})
        access, raw_refresh, _expires_at = issue_tokens_for_device(user, device)
        response = Response({'user': UserSerializer(user).data, 'token': access})
        set_refresh_cookie(response, raw_refresh)
        return response

    attempt_record.record_failure()
    track(
        events.LOGIN_FAILED,
        request=request,
        properties={'method': 'password', 'attempts': attempt_record.attempts, 'locked': attempt_record.is_locked()},
    )
    if attempt_record.is_locked():
        track(events.ACCOUNT_LOCKED, request=request, properties={'method': 'password'})
        locked_until = attempt_record.locked_until.strftime('%Y-%m-%d %H:%M UTC')
        return Response(
            {
                'error': (
                    'Account locked after too many failed login attempts. '
                    f'Access is restricted until {locked_until}. '
                    'Please contact the team to unlock your account.'
                ),
                'locked': True,
                'locked_until': attempt_record.locked_until,
            },
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    remaining = MAX_LOGIN_ATTEMPTS - attempt_record.attempts
    return Response(
        {'error': f'Invalid email or password. {remaining} attempt(s) remaining before account lockout.'},
        status=status.HTTP_401_UNAUTHORIZED,
    )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_view(request):
    """Logout the user: revoke the presented device refresh token and clear its cookie."""
    raw_refresh = request.COOKIES.get(settings.DEVICE_REFRESH_COOKIE_NAME)
    if raw_refresh:
        DeviceRefreshToken.objects.filter(
            token_hash=hash_token(raw_refresh), user=request.user, revoked_at__isnull=True
        ).update(revoked_at=timezone.now())

    track(events.USER_LOGGED_OUT, user=request.user, request=request)
    response = Response({'success': True})
    clear_refresh_cookie(response)
    return response


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def me_view(request):
    """Get current authenticated user."""
    return Response({'user': UserSerializer(request.user).data})


@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([AuthRateThrottle])
def forgot_password_view(request):
    email = request.data.get('email', '').strip()
    _SAFE_RESPONSE = Response(
        {'message': 'If an account with that email exists, a reset link has been sent.'}
    )

    if not email:
        return _SAFE_RESPONSE

    user = User.objects.filter(email=email).first()
    if user is None:
        return _SAFE_RESPONSE

    # Invalidate existing unused tokens
    PasswordResetToken.objects.filter(user=user, used=False).delete()

    reset_token = PasswordResetToken.objects.create(user=user)
    reset_url = f"{settings.FRONTEND_URL}/reset-password?token={reset_token.token}"
    first_name = user.first_name or user.email.split('@')[0]

    plain_body = (
        f"Hi {first_name},\n\n"
        f"Click this link to reset your password (valid for 1 hour):\n\n"
        f"{reset_url}\n\n"
        f"If you did not request this, ignore this email."
    )

    html_body = f"""<!DOCTYPE html>
<html>
<body style="margin:0;padding:0;background:#0f0f0f;font-family:Arial,sans-serif;color:#e5e5e5;">
  <table width="100%" cellpadding="0" cellspacing="0">
    <tr><td align="center" style="padding:40px 16px;">
      <table width="480" cellpadding="0" cellspacing="0" style="background:#1a1a1a;border-radius:12px;overflow:hidden;">
        <tr><td style="padding:32px 40px 24px;">
          <h1 style="margin:0 0 8px;font-size:22px;color:#ffffff;">AlgoUniversity</h1>
          <p style="margin:0 0 24px;font-size:14px;color:#888;">Password Reset Request</p>
          <p style="margin:0 0 16px;font-size:15px;">Hi {first_name},</p>
          <p style="margin:0 0 28px;font-size:15px;line-height:1.6;">
            We received a request to reset your AlgoUniversity password. Click the button below to choose a new one.
          </p>
          <a href="{reset_url}"
             style="display:inline-block;padding:12px 28px;background:#6366f1;color:#ffffff;
                    text-decoration:none;border-radius:8px;font-size:15px;font-weight:600;">
            Reset Password
          </a>
          <p style="margin:28px 0 0;font-size:13px;color:#666;line-height:1.6;">
            This link expires in 1 hour. If you didn't request a password reset, you can safely ignore this email.
          </p>
        </td></tr>
      </table>
    </td></tr>
  </table>
</body>
</html>"""

    try:
        send_mail(
            subject='Reset your AlgoUniversity password',
            message=plain_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=html_body,
            fail_silently=False,
        )
    except Exception:
        logger.exception("Failed to send password reset email to %s", user.email)

    return _SAFE_RESPONSE


@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([AuthRateThrottle])
def reset_password_view(request):
    token_str = request.data.get('token', '').strip()
    password = request.data.get('password', '')

    try:
        token_uuid = uuid.UUID(token_str)
    except (ValueError, AttributeError):
        return Response({'error': 'Invalid or expired reset link.'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        reset_token = PasswordResetToken.objects.select_related('user').get(token=token_uuid)
    except PasswordResetToken.DoesNotExist:
        return Response({'error': 'Invalid or expired reset link.'}, status=status.HTTP_400_BAD_REQUEST)

    if not reset_token.is_valid():
        return Response({'error': 'Invalid or expired reset link.'}, status=status.HTTP_400_BAD_REQUEST)

    if len(password) < 6:
        return Response({'error': 'Password must be at least 6 characters.'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        BreachedPasswordValidator().validate(password)
    except DjangoValidationError as e:
        return Response({'error': e.messages[0]}, status=status.HTTP_400_BAD_REQUEST)

    user = reset_token.user
    user.set_password(password)
    user.save()

    reset_token.used = True
    reset_token.save()

    return Response({'message': 'Password reset successfully.'})


def _send_otp_email(user, code):
    """Send an OTP login code from the dedicated OTP mailbox."""
    first_name = user.first_name or user.email.split('@')[0]

    plain_body = (
        f"Hi {first_name},\n\n"
        f"Your AlgoUniversity login code is: {code}\n\n"
        f"It expires in {settings.OTP_EXPIRY_MINUTES} minutes. "
        f"If you did not request this, you can safely ignore this email."
    )

    html_body = f"""<!DOCTYPE html>
<html>
<body style="margin:0;padding:0;background:#0f0f0f;font-family:Arial,sans-serif;color:#e5e5e5;">
  <table width="100%" cellpadding="0" cellspacing="0">
    <tr><td align="center" style="padding:40px 16px;">
      <table width="480" cellpadding="0" cellspacing="0" style="background:#1a1a1a;border-radius:12px;overflow:hidden;">
        <tr><td style="padding:32px 40px 24px;">
          <h1 style="margin:0 0 8px;font-size:22px;color:#ffffff;">AlgoUniversity</h1>
          <p style="margin:0 0 24px;font-size:14px;color:#888;">Your Login Code</p>
          <p style="margin:0 0 16px;font-size:15px;">Hi {first_name},</p>
          <p style="margin:0 0 20px;font-size:15px;line-height:1.6;">
            Use this code to sign in to AlgoUniversity:
          </p>
          <p style="margin:0 0 20px;font-size:32px;font-weight:700;letter-spacing:6px;color:#6366f1;">
            {code}
          </p>
          <p style="margin:0;font-size:13px;color:#666;line-height:1.6;">
            This code expires in {settings.OTP_EXPIRY_MINUTES} minutes. If you didn't request this, you can
            safely ignore this email.
          </p>
        </td></tr>
      </table>
    </td></tr>
  </table>
</body>
</html>"""

    connection = get_connection(
        host=settings.OTP_EMAIL_HOST,
        port=settings.OTP_EMAIL_PORT,
        username=settings.OTP_EMAIL_HOST_USER,
        password=settings.OTP_EMAIL_HOST_PASSWORD,
        use_tls=settings.OTP_EMAIL_USE_TLS,
    )
    send_mail(
        subject='Your AlgoUniversity login code',
        message=plain_body,
        from_email=settings.OTP_FROM_EMAIL,
        recipient_list=[user.email],
        html_message=html_body,
        fail_silently=False,
        connection=connection,
    )


@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([OtpRateThrottle])
def request_otp_view(request):
    """Request a login OTP for an existing account. Always returns the same generic
    response regardless of whether the email exists, is locked, or is rate-limited,
    to avoid leaking account existence."""
    serializer = RequestOTPSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

    _SAFE_RESPONSE = Response(
        {'message': 'If an account with that email exists, a login code has been sent.'}
    )

    email = serializer.validated_data['email'].lower()
    user = User.objects.filter(email=email).first()
    if user is None:
        return _SAFE_RESPONSE

    attempt_record = LoginAttempt.objects.filter(email=email).first()
    if attempt_record and attempt_record.is_locked():
        return _SAFE_RESPONSE

    now = timezone.now()
    last_otp = LoginOTP.objects.filter(user=user).order_by('-created_at').first()
    if last_otp and now < last_otp.created_at + timedelta(seconds=settings.OTP_RESEND_COOLDOWN_SECONDS):
        return _SAFE_RESPONSE

    recent_count = LoginOTP.objects.filter(
        user=user, created_at__gte=now - timedelta(hours=1)
    ).count()
    if recent_count >= settings.OTP_MAX_REQUESTS_PER_HOUR:
        return _SAFE_RESPONSE

    LoginOTP.objects.filter(user=user, used=False).update(used=True)

    code = generate_otp_code()
    LoginOTP.objects.create(
        user=user,
        code_hash=hash_otp_code(code),
        expires_at=now + timedelta(minutes=settings.OTP_EXPIRY_MINUTES),
    )

    try:
        _send_otp_email(user, code)
    except Exception:
        logger.exception("Failed to send OTP email to %s", user.email)
    else:
        track(events.LOGIN_OTP_REQUESTED, user=user, request=request)

    return _SAFE_RESPONSE


@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([OtpRateThrottle])
def verify_otp_view(request):
    """Verify a login OTP and return the same JWT response as password login."""
    serializer = VerifyOTPSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

    email = serializer.validated_data['email'].lower()
    otp = serializer.validated_data['otp']

    _INVALID_RESPONSE = Response(
        {'error': 'Invalid or expired code.'}, status=status.HTTP_400_BAD_REQUEST
    )

    attempt_record = LoginAttempt.objects.filter(email=email).first()
    if attempt_record and attempt_record.is_locked():
        locked_until = attempt_record.locked_until.strftime('%Y-%m-%d %H:%M UTC')
        return Response(
            {
                'error': (
                    'Account locked due to too many failed login attempts. '
                    f'Access is restricted until {locked_until}. '
                    'Please contact the team to unlock your account.'
                ),
                'locked': True,
                'locked_until': attempt_record.locked_until,
            },
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    user = User.objects.filter(email=email).first()
    if user is None:
        return _INVALID_RESPONSE

    otp_record = LoginOTP.objects.filter(user=user).order_by('-created_at').first()
    if otp_record is None or not otp_record.is_valid():
        return _INVALID_RESPONSE

    if not otp_record.matches(otp):
        otp_record.attempts += 1
        otp_record.save(update_fields=['attempts'])
        remaining = settings.OTP_MAX_ATTEMPTS - otp_record.attempts
        track(events.LOGIN_OTP_FAILED, user=user, request=request, properties={'attempts_remaining': max(remaining, 0)})
        if remaining <= 0:
            return _INVALID_RESPONSE
        return Response(
            {'error': f'Invalid code. {remaining} attempt(s) remaining before this code is invalidated.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    otp_record.used = True
    otp_record.save(update_fields=['used'])

    if attempt_record:
        attempt_record.reset()

    device, error_response = check_device_for_login(
        user,
        device_uuid=request.data.get('device_uuid'),
        fingerprint_hash=request.data.get('fingerprint_hash', ''),
        user_agent=request.META.get('HTTP_USER_AGENT', ''),
        platform=request.data.get('platform', ''),
        request=request,
    )
    if error_response is not None:
        return error_response

    log_device_audit(user, 'login_success', device=device, request=request)
    identify(user)
    track(events.USER_LOGGED_IN, user=user, request=request, properties={'method': 'otp'})
    access, raw_refresh, _expires_at = issue_tokens_for_device(user, device)
    response = Response({'user': UserSerializer(user).data, 'token': access})
    set_refresh_cookie(response, raw_refresh)
    return response


def _send_password_reset_otp_email(user, code):
    """Send a password-reset OTP from the dedicated OTP mailbox (the dedicated OTP mailbox)."""
    first_name = user.first_name or user.email.split('@')[0]

    plain_body = (
        f"Hi {first_name},\n\n"
        f"Your AlgoUniversity password reset code is: {code}\n\n"
        f"It expires in {settings.OTP_EXPIRY_MINUTES} minutes. "
        f"If you did not request a password reset, you can safely ignore this email."
    )

    html_body = f"""<!DOCTYPE html>
<html>
<body style="margin:0;padding:0;background:#0f0f0f;font-family:Arial,sans-serif;color:#e5e5e5;">
  <table width="100%" cellpadding="0" cellspacing="0">
    <tr><td align="center" style="padding:40px 16px;">
      <table width="480" cellpadding="0" cellspacing="0" style="background:#1a1a1a;border-radius:12px;overflow:hidden;">
        <tr><td style="padding:32px 40px 24px;">
          <h1 style="margin:0 0 8px;font-size:22px;color:#ffffff;">AlgoUniversity</h1>
          <p style="margin:0 0 24px;font-size:14px;color:#888;">Password Reset Code</p>
          <p style="margin:0 0 16px;font-size:15px;">Hi {first_name},</p>
          <p style="margin:0 0 20px;font-size:15px;line-height:1.6;">
            Use the code below to reset your AlgoUniversity password:
          </p>
          <p style="margin:0 0 20px;font-size:32px;font-weight:700;letter-spacing:6px;color:#6366f1;">
            {code}
          </p>
          <p style="margin:0;font-size:13px;color:#666;line-height:1.6;">
            This code expires in {settings.OTP_EXPIRY_MINUTES} minutes. If you didn't request a
            password reset, you can safely ignore this email.
          </p>
        </td></tr>
      </table>
    </td></tr>
  </table>
</body>
</html>"""

    connection = get_connection(
        host=settings.OTP_EMAIL_HOST,
        port=settings.OTP_EMAIL_PORT,
        username=settings.OTP_EMAIL_HOST_USER,
        password=settings.OTP_EMAIL_HOST_PASSWORD,
        use_tls=settings.OTP_EMAIL_USE_TLS,
    )
    send_mail(
        subject='Your AlgoUniversity password reset code',
        message=plain_body,
        from_email=settings.OTP_FROM_EMAIL,
        recipient_list=[user.email],
        html_message=html_body,
        fail_silently=False,
        connection=connection,
    )


@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([OtpRateThrottle])
def password_reset_request_view(request):
    """Send a password-reset OTP to the registered email address.
    Always returns the same safe response to avoid leaking account existence."""
    _SAFE_RESPONSE = Response(
        {'message': 'If an account with that email exists, a reset code has been sent.'}
    )

    email = request.data.get('email', '').strip().lower()
    if not email:
        return _SAFE_RESPONSE

    user = User.objects.filter(email=email).first()
    if user is None:
        return _SAFE_RESPONSE

    attempt_record = LoginAttempt.objects.filter(email=email).first()
    if attempt_record and attempt_record.is_locked():
        return _SAFE_RESPONSE

    now = timezone.now()
    last_otp = PasswordResetOTP.objects.filter(user=user).order_by('-created_at').first()
    if last_otp and now < last_otp.created_at + timedelta(seconds=settings.OTP_RESEND_COOLDOWN_SECONDS):
        return _SAFE_RESPONSE

    recent_count = PasswordResetOTP.objects.filter(
        user=user, created_at__gte=now - timedelta(hours=1)
    ).count()
    if recent_count >= settings.OTP_MAX_REQUESTS_PER_HOUR:
        return _SAFE_RESPONSE

    PasswordResetOTP.objects.filter(user=user, used=False).update(used=True)

    code = generate_otp_code()
    PasswordResetOTP.objects.create(
        user=user,
        code_hash=hash_otp_code(code),
        expires_at=now + timedelta(minutes=settings.OTP_EXPIRY_MINUTES),
    )

    try:
        _send_password_reset_otp_email(user, code)
    except Exception:
        logger.exception("Failed to send password reset OTP email to %s", user.email)
    else:
        track(events.PASSWORD_RESET_REQUESTED, user=user, request=request)

    return _SAFE_RESPONSE


@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([OtpRateThrottle])
def password_reset_verify_otp_view(request):
    """Verify a password-reset OTP. On success, returns a short-lived reset_session_token
    (15 min) that the frontend must present to /password-reset/set-password."""
    email = request.data.get('email', '').strip().lower()
    otp = request.data.get('otp', '').strip()

    _INVALID_RESPONSE = Response(
        {'error': 'Invalid or expired code.'}, status=status.HTTP_400_BAD_REQUEST
    )

    if not email or not otp:
        return _INVALID_RESPONSE

    attempt_record = LoginAttempt.objects.filter(email=email).first()
    if attempt_record and attempt_record.is_locked():
        locked_until = attempt_record.locked_until.strftime('%Y-%m-%d %H:%M UTC')
        return Response(
            {
                'error': (
                    'Account locked due to too many failed login attempts. '
                    f'Access is restricted until {locked_until}. '
                    'Please contact the team to unlock your account.'
                ),
                'locked': True,
                'locked_until': attempt_record.locked_until,
            },
            status=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    user = User.objects.filter(email=email).first()
    if user is None:
        return _INVALID_RESPONSE

    otp_record = PasswordResetOTP.objects.filter(user=user).order_by('-created_at').first()
    if otp_record is None or not otp_record.is_valid():
        return _INVALID_RESPONSE

    if not otp_record.matches(otp):
        otp_record.attempts += 1
        otp_record.save(update_fields=['attempts'])
        remaining = settings.OTP_MAX_ATTEMPTS - otp_record.attempts
        track(events.LOGIN_OTP_FAILED, user=user, request=request, properties={'purpose': 'password_reset', 'attempts_remaining': max(remaining, 0)})
        if remaining <= 0:
            return _INVALID_RESPONSE
        return Response(
            {'error': f'Invalid code. {remaining} attempt(s) remaining before this code is invalidated.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    reset_token = uuid.uuid4()
    otp_record.used = True
    otp_record.reset_session_token = reset_token
    otp_record.reset_session_expires_at = timezone.now() + timedelta(minutes=PASSWORD_RESET_SESSION_MINUTES)
    otp_record.save(update_fields=['used', 'reset_session_token', 'reset_session_expires_at'])

    track(events.PASSWORD_RESET_OTP_VERIFIED, user=user, request=request)
    return Response({'reset_token': str(reset_token)})


@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([OtpRateThrottle])
def password_reset_set_password_view(request):
    """Set a new password using a valid reset_session_token obtained after OTP verification.
    Revokes all device refresh tokens so the user must log in again with the new password."""
    reset_token_str = request.data.get('reset_token', '').strip()
    password = request.data.get('password', '')
    confirm_password = request.data.get('confirm_password', '')

    try:
        token_uuid = uuid.UUID(reset_token_str)
    except (ValueError, AttributeError):
        return Response({'error': 'Invalid or expired reset session.'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        otp_record = PasswordResetOTP.objects.select_related('user').get(reset_session_token=token_uuid)
    except PasswordResetOTP.DoesNotExist:
        return Response({'error': 'Invalid or expired reset session.'}, status=status.HTTP_400_BAD_REQUEST)

    if not otp_record.is_reset_session_valid():
        return Response({'error': 'Invalid or expired reset session.'}, status=status.HTTP_400_BAD_REQUEST)

    if len(password) < 6:
        return Response({'error': 'Password must be at least 6 characters.'}, status=status.HTTP_400_BAD_REQUEST)

    if password != confirm_password:
        return Response({'error': 'Passwords do not match.'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        BreachedPasswordValidator().validate(password)
    except DjangoValidationError as e:
        return Response({'error': e.messages[0]}, status=status.HTTP_400_BAD_REQUEST)

    user = otp_record.user
    user.set_password(password)
    user.save()

    otp_record.reset_session_token = None
    otp_record.save(update_fields=['reset_session_token'])

    DeviceRefreshToken.objects.filter(user=user, revoked_at__isnull=True).update(revoked_at=timezone.now())

    track(events.PASSWORD_RESET_COMPLETED, user=user, request=request)
    return Response({'message': 'Password changed successfully. Please log in with your new password.'})


@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([AuthRateThrottle])
def refresh_view(request):
    """Mint a new access token from the HttpOnly device refresh-token cookie.
    AllowAny because the cookie — not a Bearer header — is the credential here."""
    raw_refresh = request.COOKIES.get(settings.DEVICE_REFRESH_COOKIE_NAME)
    if not raw_refresh:
        return Response({'error': 'No refresh token.', 'code': 'REFRESH_MISSING'}, status=status.HTTP_401_UNAUTHORIZED)

    token_row = DeviceRefreshToken.objects.select_related('user', 'device').filter(
        token_hash=hash_token(raw_refresh)
    ).first()
    if token_row is None:
        response = Response({'error': 'Invalid refresh token.', 'code': 'REFRESH_INVALID'}, status=status.HTTP_401_UNAUTHORIZED)
        clear_refresh_cookie(response)
        return response

    outcome, new_access, new_raw_refresh = rotate_refresh_token(token_row, request)

    if outcome == 'ok':
        response = Response({'token': new_access})
        set_refresh_cookie(response, new_raw_refresh)
        return response

    error_by_outcome = {
        'reuse_detected': ('Session invalidated. Please log in again.', 'REFRESH_REUSE_DETECTED'),
        'expired': ('Refresh token expired.', 'REFRESH_EXPIRED'),
        'device_inactive': ('Device no longer active.', 'DEVICE_INACTIVE'),
        'device_mismatch': ('Device mismatch.', 'DEVICE_MISMATCH'),
    }
    message, code = error_by_outcome[outcome]
    track(events.SESSION_REFRESH_FAILED, user=token_row.user, request=request, properties={'reason': code})
    response = Response({'error': message, 'code': code}, status=status.HTTP_401_UNAUTHORIZED)
    clear_refresh_cookie(response)
    return response
