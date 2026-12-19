from django.urls import path
from . import views


urlpatterns = [
    path('<slug:cohort_slug>/threads', views.threads, name='community-threads'),
    path('<slug:cohort_slug>/threads/<int:thread_id>/replies', views.replies, name='community-replies'),
    path('<slug:cohort_slug>/threads/<int:thread_id>/pin', views.pin_thread, name='community-pin'),
    path('<slug:cohort_slug>/threads/<int:thread_id>/accepted-reply', views.accept_reply, name='community-accepted-reply'),
]
