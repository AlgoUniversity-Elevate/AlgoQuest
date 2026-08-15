from django.urls import path
from . import views

urlpatterns = [
    path('/<slug:cohort_slug>', views.admin_curriculum_detail, name='admin-curriculum-detail'),
    path('/videos/<int:video_id>/sync-to-stream', views.sync_video_to_stream, name='sync-video-to-stream'),
]
