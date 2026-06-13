from django.urls import path
from . import views

urlpatterns = [
    path('/lesson/<int:lesson_id>/complete', views.mark_lesson_complete, name='lesson-complete'),
    path('/lesson/<int:lesson_id>/checklist', views.lesson_checklist, name='lesson-checklist'),
    path('/lesson/<int:lesson_id>/mcq', views.submit_mcq, name='lesson-mcq-submit'),
]