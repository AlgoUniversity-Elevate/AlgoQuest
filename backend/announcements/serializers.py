from rest_framework import serializers

from .models import Announcement, AnnouncementRecipient


class AnnouncementSerializer(serializers.ModelSerializer):
    batch_name = serializers.CharField(
        source='batch.name',
        read_only=True,
    )

    recipient_count = serializers.SerializerMethodField()

    def get_recipient_count(self, obj):
        return obj.recipients.count()

    class Meta:
        model = Announcement

        fields = [
            'id',
            'title',
            'message',
            'target_url',
            'batch',
            'batch_name',
            'progress_segment',
            'status',
            'scheduled_at',
            'sent_at',
            'created_at',
            'recipient_count',
        ]

        read_only_fields = [
            'id',
            'status',
            'sent_at',
            'created_at',
        ]


class AnnouncementRecipientSerializer(serializers.ModelSerializer):
    class Meta:
        model = AnnouncementRecipient

        fields = [
            'id',
            'email',
            'delivery_status',
            'delivered_at',
            'opened_at',
            'clicked_at',
            'click_count',
        ]
