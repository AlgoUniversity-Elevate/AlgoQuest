# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.urls import path
from . import views

urlpatterns = [
    path('/<slug:cohort_slug>', views.curriculum_detail, name='curriculum-detail'),
    path('/<slug:cohort_slug>/search-index', views.search_index, name='search-index'),
    path('/<slug:cohort_slug>/lesson/<int:lesson_id>', views.lesson_detail, name='lesson-detail'),
    path('/<slug:cohort_slug>/calendar', views.calendar_events, name='calendar-events'),
    path('/<slug:cohort_slug>/notes', views.notes_diary, name='notes-diary'),
    path('/<slug:cohort_slug>/lesson/<int:lesson_id>/notes', views.lesson_notes, name='lesson-notes'),
    path('/<slug:cohort_slug>/lesson/<int:lesson_id>/notes/<int:note_id>', views.delete_lesson_note, name='delete-lesson-note'),
    # Discussion / Lecture Thread
    path('/<slug:cohort_slug>/lesson/<int:lesson_id>/discussion', views.lesson_discussion, name='lesson-discussion'),
    path('/<slug:cohort_slug>/lesson/<int:lesson_id>/discussion/<int:post_id>', views.edit_or_delete_lesson_post, name='edit-delete-lesson-post'),
    path('/<slug:cohort_slug>/lesson/<int:lesson_id>/discussion/<int:post_id>/reply', views.lesson_post_reply, name='lesson-post-reply'),
    path('/<slug:cohort_slug>/lesson/<int:lesson_id>/discussion/<int:post_id>/reply/<int:reply_id>', views.edit_or_delete_lesson_reply, name='edit-delete-lesson-reply'),
    path('/<slug:cohort_slug>/lesson/<int:lesson_id>/discussion/<int:post_id>/upvote', views.upvote_lesson_post, name='upvote-lesson-post'),
    path('/lessons/<int:lesson_id>/generate-flashcards', views.generate_flashcards, name='generate-flashcards'),
    path('/lessons/<int:lesson_id>/generate-quiz', views.generate_quiz, name='generate-quiz'),
    path('/lessons/<int:lesson_id>/evaluate-quiz', views.evaluate_quiz, name='evaluate-quiz'),
    path('/lessons/<int:lesson_id>/assistant/suggestions', views.lesson_assistant_suggestions, name='lesson-assistant-suggestions'),                          
    path('/lessons/<int:lesson_id>/assistant', views.lesson_assistant_ask, name='lesson-assistant-ask'),  
    path('/<slug:cohort_slug>/lesson/<int:lesson_id>/sync-duration', views.sync_lesson_video_duration, name='sync-lesson-video-duration'),
]
