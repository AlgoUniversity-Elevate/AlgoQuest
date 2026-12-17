# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.urls import path

from . import views

urlpatterns = [
    path('', views.list_notifications, name='notifications-list'),
    path('/unread-count', views.unread_count, name='notifications-unread-count'),
    path('/<int:notification_id>/read', views.mark_notification_read, name='notifications-mark-read'),
    path('/read-all', views.mark_all_notifications_read, name='notifications-mark-all-read'),
    path('/preferences', views.notification_preferences, name='notifications-preferences'),
    path('/unsubscribe', views.unsubscribe_notification, name='notifications-unsubscribe'),
]
