# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.urls import path
from . import views

urlpatterns = [
    path('/<str:cohort_slug>/continue-learning', views.continue_learning_view, name='continue-learning'),
    path('/lesson/<int:lesson_id>/complete', views.mark_lesson_complete, name='lesson-complete'),
    path('/lesson/<int:lesson_id>/position', views.lesson_watch_position, name='lesson-watch-position'),
    path('/lesson/<int:lesson_id>/checklist', views.lesson_checklist, name='lesson-checklist'),
    path('/lesson/<int:lesson_id>/mcq', views.submit_mcq, name='lesson-mcq-submit'),
    path('/recent-lessons', views.recent_lessons_view, name='recent-lessons'),
    path('/lesson/<int:lesson_id>/bookmark', views.toggle_bookmark, name='toggle-bookmark'),
    path('/bookmarks', views.list_bookmarks, name='list-bookmarks'),
]