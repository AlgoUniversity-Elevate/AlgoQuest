# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Background email tasks for authentication and password resets."""

import logging
import smtplib

from celery import shared_task
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import get_connection, send_mail

from config.celery import AlgoQuestTask

from .models import PasswordResetToken

logger = logging.getLogger(__name__)
User = get_user_model()

TRANSIENT_EMAIL_ERRORS = (smtplib.SMTPException, OSError, TimeoutError)


class EmailTask(AlgoQuestTask):
    """Base email task that redacts arguments from dead-letter logs."""

    abstract = True
    log_args = False


def _otp_connection():
    return get_connection(
        host=settings.OTP_EMAIL_HOST,
        port=settings.OTP_EMAIL_PORT,
        username=settings.OTP_EMAIL_HOST_USER,
        password=settings.OTP_EMAIL_HOST_PASSWORD,
        use_tls=settings.OTP_EMAIL_USE_TLS,
    )


@shared_task(
    base=EmailTask,
    bind=True,
    ignore_result=True,
    autoretry_for=TRANSIENT_EMAIL_ERRORS,
    retry_backoff=10,
    retry_backoff_max=120,
    retry_jitter=True,
    max_retries=3,
)
def send_password_reset_email_task(self, user_id: int, reset_token_id: int) -> None:
    """Send a password reset link email without storing the token in the broker."""
    reset_token = (
        PasswordResetToken.objects.select_related('user')
        .filter(pk=reset_token_id, user_id=user_id, used=False)
        .first()
    )
    if reset_token is None or not reset_token.is_valid():
        logger.info(
            'Skipping password reset email for user_id=%s token_id=%s (missing or expired)',
            user_id,
            reset_token_id,
        )
        return

    user = reset_token.user
    reset_url = f'{settings.FRONTEND_URL}/reset-password?token={reset_token.token}'
    first_name = user.first_name or user.email.split('@')[0]

    plain_body = (
        f'Hi {first_name},\n\n'
        f'Click this link to reset your password (valid for 1 hour):\n\n'
        f'{reset_url}\n\n'
        f'If you did not request this, ignore this email.'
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

    send_mail(
        subject='Reset your AlgoUniversity password',
        message=plain_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        html_message=html_body,
        fail_silently=False,
    )


@shared_task(
    base=EmailTask,
    bind=True,
    ignore_result=True,
    autoretry_for=TRANSIENT_EMAIL_ERRORS,
    retry_backoff=5,
    retry_backoff_max=60,
    retry_jitter=True,
    max_retries=3,
)
def send_login_otp_email_task(self, user_id: int, code: str) -> None:
    """Send an OTP login code from the dedicated OTP mailbox."""
    user = User.objects.filter(pk=user_id).first()
    if user is None:
        return

    first_name = user.first_name or user.email.split('@')[0]

    plain_body = (
        f'Hi {first_name},\n\n'
        f'Your AlgoUniversity login code is: {code}\n\n'
        f'It expires in {settings.OTP_EXPIRY_MINUTES} minutes. '
        f'If you did not request this, you can safely ignore this email.'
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

    send_mail(
        subject='Your AlgoUniversity login code',
        message=plain_body,
        from_email=settings.OTP_FROM_EMAIL,
        recipient_list=[user.email],
        html_message=html_body,
        fail_silently=False,
        connection=_otp_connection(),
    )


@shared_task(
    base=EmailTask,
    bind=True,
    ignore_result=True,
    autoretry_for=TRANSIENT_EMAIL_ERRORS,
    retry_backoff=5,
    retry_backoff_max=60,
    retry_jitter=True,
    max_retries=3,
)
def send_password_reset_otp_email_task(self, user_id: int, code: str) -> None:
    """Send a password-reset OTP from the dedicated OTP mailbox."""
    user = User.objects.filter(pk=user_id).first()
    if user is None:
        return

    first_name = user.first_name or user.email.split('@')[0]

    plain_body = (
        f'Hi {first_name},\n\n'
        f'Your AlgoUniversity password reset code is: {code}\n\n'
        f'It expires in {settings.OTP_EXPIRY_MINUTES} minutes. '
        f'If you did not request a password reset, you can safely ignore this email.'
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

    send_mail(
        subject='Your AlgoUniversity password reset code',
        message=plain_body,
        from_email=settings.OTP_FROM_EMAIL,
        recipient_list=[user.email],
        html_message=html_body,
        fail_silently=False,
        connection=_otp_connection(),
    )
