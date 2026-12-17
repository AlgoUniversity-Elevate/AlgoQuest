# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from rest_framework import serializers

from .models import Notification, NotificationType


class NotificationActorSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.SerializerMethodField()
    avatar = serializers.URLField()

    def get_name(self, obj):
        full_name = obj.get_full_name().strip()
        return full_name or obj.email or obj.username


class NotificationSerializer(serializers.ModelSerializer):
    notificationType = serializers.CharField(source='notification_type')
    isRead = serializers.BooleanField(source='is_read')
    readAt = serializers.DateTimeField(source='read_at')
    createdAt = serializers.DateTimeField(source='created_at')
    actor = NotificationActorSerializer(read_only=True)

    class Meta:
        model = Notification
        fields = (
            'id',
            'notificationType',
            'title',
            'body',
            'link',
            'metadata',
            'isRead',
            'readAt',
            'createdAt',
            'actor',
        )


class NotificationPreferenceItemSerializer(serializers.Serializer):
    notificationType = serializers.ChoiceField(choices=NotificationType.values)
    inAppEnabled = serializers.BooleanField(required=False)
    emailEnabled = serializers.BooleanField(required=False)
    pushEnabled = serializers.BooleanField(required=False)
    whatsappEnabled = serializers.BooleanField(required=False)
