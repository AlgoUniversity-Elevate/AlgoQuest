from django.urls import path
from . import views

urlpatterns = [
    path('/<slug:cohort_slug>', views.curriculum_detail, name='curriculum-detail'),
    path('/<slug:cohort_slug>/lesson/<int:lesson_id>', views.lesson_detail, name='lesson-detail'),
    path('/<slug:cohort_slug>/calendar', views.calendar_events, name='calendar-events'),
]
