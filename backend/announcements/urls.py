from django.urls import path

from . import views

urlpatterns = [
   path(
    '<int:announcement_id>/send/',
    views.send_announcement_now,
    name='announcement-send',
),
    path(
    '<int:announcement_id>/schedule/',
    views.schedule_announcement,
    name='announcement-schedule',
),
    path(
    '<int:announcement_id>/stats/',
    views.announcement_stats,
    name='announcement-stats',
),
    path(
    'track/open/<uuid:token>/',
    views.track_announcement_open,
    name='announcement-track-open',
),
path(
    'track/click/<uuid:token>/',
    views.track_announcement_click,
    name='announcement-track-click',
),
    path('', views.announcements_list_create, name='announcements-list-create'),
    path(
        '<int:announcement_id>/',
        views.announcement_detail,
        name='announcement-detail',
    ),
    path(
        '<int:announcement_id>/preview/',
        views.announcement_preview,
        name='announcement-preview',
    ),
]
