# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from typing import Any, Callable

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.utils.html import escape

from .models import Notification, NotificationChannel

ChannelHandler = Callable[..., Notification | None]


def _frontend_base_url() -> str:
    return getattr(settings, 'FRONTEND_URL', 'http://localhost:5173').rstrip('/')


def _build_full_link(path_or_url: str) -> str:
    if not path_or_url:
        return _frontend_base_url()
    if path_or_url.startswith('http://') or path_or_url.startswith('https://'):
        return path_or_url
    if ':' in path_or_url.split('/', 1)[0]:
        return _frontend_base_url()
    normalized = path_or_url if path_or_url.startswith('/') else f'/{path_or_url}'
    return f'{_frontend_base_url()}{normalized}'


def deliver_in_app(
    *,
    recipient: Any,
    notification_type: str,
    title: str,
    body: str,
    link: str,
    actor: Any,
    metadata: dict[str, Any],
) -> Notification:
    return Notification.objects.create(
        recipient=recipient,
        actor=actor,
        notification_type=notification_type,
        title=title,
        body=body,
        link=link,
        metadata=metadata,
    )


def deliver_email(
    *,
    recipient: Any,
    notification_type: str,
    title: str,
    body: str,
    link: str,
    actor: Any,
    metadata: dict[str, Any],
) -> None:
    recipient_email = getattr(recipient, 'email', '')
    if not recipient_email:
        return None

    from .services import make_unsubscribe_token

    base_url = _frontend_base_url()
    action_url = _build_full_link(link)
    token = make_unsubscribe_token(
        user_id=recipient.pk,
        notification_type=notification_type,
        channel=NotificationChannel.EMAIL,
    )
    unsubscribe_url = f'{base_url}/notifications/unsubscribe?token={token}'
    preferences_url = f'{base_url}/profile?tab=settings'

    text_lines = [title, '']
    if body:
        text_lines.extend([body, ''])
    text_lines.extend([
        f'View details: {action_url}',
        '',
        f'Manage notification preferences: {preferences_url}',
        f'Unsubscribe from these emails: {unsubscribe_url}',
    ])

    body_html = (
        f'<p style="margin:0 0 16px;color:#3f3f46;font-size:14px;line-height:1.5;">{escape(body)}</p>'
        if body
        else ''
    )
    html_body = (
        '<div style="font-family:system-ui,-apple-system,sans-serif;max-width:560px;margin:0 auto;padding:24px;color:#18181b;">'
        f'<h2 style="margin:0 0 12px;font-size:18px;font-weight:600;">{escape(title)}</h2>'
        f'{body_html}'
        f'<p style="margin:0 0 24px;"><a href="{escape(action_url)}" style="display:inline-block;padding:10px 18px;background:#dc2626;color:#ffffff;text-decoration:none;border-radius:8px;font-size:14px;font-weight:600;">View in AlgoQuest</a></p>'
        '<hr style="border:none;border-top:1px solid #e4e4e7;margin:20px 0;" />'
        '<p style="margin:0;color:#71717a;font-size:12px;line-height:1.5;">'
        f'<a href="{escape(preferences_url)}" style="color:#71717a;">Notification preferences</a>'
        ' &middot; '
        f'<a href="{escape(unsubscribe_url)}" style="color:#71717a;">Unsubscribe</a>'
        '</p>'
        '</div>'
    )

    message = EmailMultiAlternatives(
        subject=f'[AlgoQuest] {title}',
        body='\n'.join(text_lines),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[recipient_email],
        headers={'List-Unsubscribe': f'<{unsubscribe_url}>'},
    )
    message.attach_alternative(html_body, 'text/html')
    message.send(fail_silently=False)
    return None


CHANNEL_REGISTRY: dict[str, tuple[str, ChannelHandler]] = {}


def register_channel(
    channel_name: str,
    preference_field: str,
    handler: ChannelHandler,
) -> None:
    CHANNEL_REGISTRY[channel_name] = (preference_field, handler)


def get_registered_channels() -> list[tuple[str, str, ChannelHandler]]:
    return [
        (name, pref_field, handler)
        for name, (pref_field, handler) in CHANNEL_REGISTRY.items()
    ]


register_channel(NotificationChannel.IN_APP, 'in_app_enabled', deliver_in_app)
register_channel(NotificationChannel.EMAIL, 'email_enabled', deliver_email)
