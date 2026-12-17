# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import logging

from django.core import signing
from django.db import transaction

from .channels import get_registered_channels
from .models import (
    Notification,
    NotificationChannel,
    NotificationPreference,
    NotificationType,
)

logger = logging.getLogger(__name__)

UNSUBSCRIBE_TOKEN_SALT = 'notifications-unsubscribe'
UNSUBSCRIBE_TOKEN_MAX_AGE_SECONDS = 60 * 60 * 24 * 30

DEFAULT_CHANNEL_FLAGS: dict[str, bool] = {
    'in_app_enabled': True,
    'email_enabled': True,
    'push_enabled': False,
    'whatsapp_enabled': False,
}

NOTIFICATION_TYPE_METADATA: dict[str, tuple[str, str]] = {
    NotificationType.DISCUSSION_REPLY: (
        'Discussion replies',
        'Notify me when someone replies to my lesson discussion post.',
    ),
    NotificationType.REMINDER: (
        'Learning reminders',
        'Reminders to continue lessons and keep your streak going.',
    ),
    NotificationType.WEEKLY_SUMMARY: (
        'Weekly summaries',
        'Weekly recap of lessons completed and progress.',
    ),
    NotificationType.DEADLINE: (
        'Deadlines',
        'Upcoming cohort, assignment, and CTF deadlines.',
    ),
}

CHANNEL_PREFERENCE_FIELDS: dict[str, str] = {
    NotificationChannel.IN_APP: 'in_app_enabled',
    NotificationChannel.EMAIL: 'email_enabled',
    NotificationChannel.WEB_PUSH: 'push_enabled',
    NotificationChannel.WHATSAPP: 'whatsapp_enabled',
}

API_TO_MODEL_FIELDS: dict[str, str] = {
    'inAppEnabled': 'in_app_enabled',
    'emailEnabled': 'email_enabled',
    'pushEnabled': 'push_enabled',
    'whatsappEnabled': 'whatsapp_enabled',
}


def make_unsubscribe_token(
    user_id: int,
    notification_type: str,
    channel: str = NotificationChannel.EMAIL,
) -> str:
    return signing.dumps(
        {
            'user_id': user_id,
            'notification_type': notification_type,
            'channel': channel,
        },
        salt=UNSUBSCRIBE_TOKEN_SALT,
    )


def parse_unsubscribe_token(
    token: str,
    max_age: int = UNSUBSCRIBE_TOKEN_MAX_AGE_SECONDS,
) -> dict:
    try:
        payload = signing.loads(
            token,
            salt=UNSUBSCRIBE_TOKEN_SALT,
            max_age=max_age,
        )
    except signing.BadSignature as exc:
        raise ValueError('Invalid or expired unsubscribe token.') from exc

    if not isinstance(payload, dict):
        raise ValueError('Invalid unsubscribe token payload.')

    user_id = payload.get('user_id')
    notification_type = payload.get('notification_type')
    channel = payload.get('channel')

    valid_types = {*NotificationType.values, 'all'}
    if (
        not isinstance(user_id, int)
        or notification_type not in valid_types
        or channel not in NotificationChannel.values
    ):
        raise ValueError('Invalid unsubscribe token fields.')

    return {
        'user_id': user_id,
        'notification_type': notification_type,
        'channel': channel,
    }


def _flags_from_pref(pref: NotificationPreference | None) -> dict[str, bool]:
    if pref is None:
        return dict(DEFAULT_CHANNEL_FLAGS)
    return {
        field: getattr(pref, field)
        for field in DEFAULT_CHANNEL_FLAGS
    }


def _serialize_preference(notification_type: str, pref: NotificationPreference | None) -> dict:
    label, description = NOTIFICATION_TYPE_METADATA[notification_type]
    flags = _flags_from_pref(pref)
    return {
        'notificationType': notification_type,
        'label': label,
        'description': description,
        **{api_key: flags[model_field] for api_key, model_field in API_TO_MODEL_FIELDS.items()},
    }


def get_effective_preference_flags(user, notification_type: str) -> dict[str, bool]:
    pref = NotificationPreference.objects.filter(
        user=user,
        notification_type=notification_type,
    ).first()
    return _flags_from_pref(pref)


def get_all_preferences_for_user(user) -> list[dict]:
    existing = {
        pref.notification_type: pref
        for pref in NotificationPreference.objects.filter(user=user)
    }
    return [
        _serialize_preference(notification_type, existing.get(notification_type))
        for notification_type in NotificationType.values
    ]


@transaction.atomic
def update_preferences_for_user(user, updates: list[dict]) -> list[dict]:
    for item in updates:
        pref, _ = NotificationPreference.objects.get_or_create(
            user=user,
            notification_type=item['notificationType'],
            defaults=DEFAULT_CHANNEL_FLAGS,
        )
        changed_fields = []
        for api_key, model_field in API_TO_MODEL_FIELDS.items():
            if api_key in item:
                setattr(pref, model_field, bool(item[api_key]))
                changed_fields.append(model_field)
        if changed_fields:
            pref.save(update_fields=[*changed_fields, 'updated_at'])
    return get_all_preferences_for_user(user)


def disable_channel_for_user(user, notification_type: str, channel: str) -> None:
    model_field = CHANNEL_PREFERENCE_FIELDS.get(channel)
    if not model_field:
        raise ValueError(f'Unsupported channel: {channel}')

    target_types = list(NotificationType.values) if notification_type == 'all' else [notification_type]
    for target_type in target_types:
        defaults = {**DEFAULT_CHANNEL_FLAGS, model_field: False}
        pref, created = NotificationPreference.objects.get_or_create(
            user=user,
            notification_type=target_type,
            defaults=defaults,
        )
        if not created and getattr(pref, model_field):
            setattr(pref, model_field, False)
            pref.save(update_fields=[model_field, 'updated_at'])


def notify_user(
    *,
    recipient,
    notification_type: str,
    title: str,
    body: str = '',
    link: str = '',
    actor=None,
    metadata: dict | None = None,
    channels: list[str] | None = None,
) -> Notification | None:
    flags = get_effective_preference_flags(recipient, notification_type)
    registered = get_registered_channels()
    if channels is not None:
        allowed = set(channels)
        registered = [entry for entry in registered if entry[0] in allowed]

    created_notification: Notification | None = None
    payload_metadata = metadata or {}

    for channel_name, preference_field, handler in registered:
        if not flags.get(preference_field, False):
            continue
        try:
            result = handler(
                recipient=recipient,
                notification_type=notification_type,
                title=title,
                body=body,
                link=link,
                actor=actor,
                metadata=payload_metadata,
            )
            if isinstance(result, Notification):
                created_notification = result
        except Exception:
            logger.exception(
                'Notification delivery failed on channel %s for user %s',
                channel_name,
                recipient.pk,
            )

    return created_notification


def _display_name(user) -> str:
    full_name = user.get_full_name().strip() if hasattr(user, 'get_full_name') else ''
    return full_name or getattr(user, 'email', '') or getattr(user, 'username', 'Someone')


def notify_discussion_reply(reply, cohort_slug: str) -> Notification | None:
    post = reply.post
    if post.user_id == reply.user_id:
        return None

    actor_name = _display_name(reply.user)
    lesson = post.lesson
    snippet = reply.content.strip()
    if len(snippet) > 160:
        snippet = f'{snippet[:157]}...'

    title = f'{actor_name} replied to your post in "{lesson.title}"'
    link = f'/cohort/{cohort_slug}/curriculum?lesson={lesson.id}&post={post.id}'
    return notify_user(
        recipient=post.user,
        actor=reply.user,
        notification_type=NotificationType.DISCUSSION_REPLY,
        title=title,
        body=snippet,
        link=link,
        metadata={
            'cohortSlug': cohort_slug,
            'lessonId': lesson.id,
            'postId': post.id,
            'replyId': reply.id,
        },
    )
