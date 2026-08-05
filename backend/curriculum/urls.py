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
    # Assignments
    path('/<slug:cohort_slug>/modules/<int:module_id>/assignments', views.module_assignments, name='module-assignments'),
    path('/<slug:cohort_slug>/assignments/<int:assignment_id>', views.assignment_detail_view, name='assignment-detail'),
    path('/<slug:cohort_slug>/assignments/<int:assignment_id>/submissions', views.assignment_submissions, name='assignment-submissions'),
    path('/<slug:cohort_slug>/assignments/<int:assignment_id>/submit', views.submit_assignment, name='submit-assignment'),
    path('/<slug:cohort_slug>/submissions/<int:submission_id>/grade', views.grade_submission, name='grade-submission'),
]
