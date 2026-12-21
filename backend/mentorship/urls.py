# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.urls import path

from . import views

urlpatterns = [
    path('/mentors', views.mentor_list, name='mentorship-mentors'),
    path('/mentors/<int:mentor_id>/slots', views.mentor_slots, name='mentorship-mentor-slots'),
    path('/sessions', views.session_list_create, name='mentorship-sessions'),
    path('/sessions/<int:session_id>', views.session_detail, name='mentorship-session-detail'),
    path('/sessions/<int:session_id>/reschedule', views.reschedule_session, name='mentorship-session-reschedule'),
    path('/sessions/<int:session_id>/cancel', views.cancel_session, name='mentorship-session-cancel'),
    path('/sessions/<int:session_id>/notes', views.update_session_notes, name='mentorship-session-notes'),
    path('/sessions/<int:session_id>/feedback', views.submit_session_feedback, name='mentorship-session-feedback'),
    path('/sessions/<int:session_id>/ics', views.download_session_ics, name='mentorship-session-ics'),
    path('/calendar/<uuid:token>.ics', views.calendar_feed_ics, name='mentorship-calendar-feed'),
    path('/mentor/availability', views.mentor_availability, name='mentorship-mentor-availability'),
    path('/mentor/overrides', views.mentor_overrides, name='mentorship-mentor-overrides'),
    path('/mentor/overrides/<int:override_id>', views.mentor_override_delete, name='mentorship-mentor-override-delete'),
]
