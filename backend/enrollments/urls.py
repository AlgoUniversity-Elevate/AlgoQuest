# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.urls import path, re_path
from . import views

urlpatterns = [
    path('', views.enrollments_view, name='enrollments'),
    re_path(r'^/check/?$', views.enrollment_check, name='enrollment-check'),
    re_path(r'^/refunds/?$', views.my_refunds, name='my-refunds'),
    re_path(r'^/(?P<enrollment_id>\d+)/refund/?$', views.enrollment_refund, name='enrollment-refund'),
]
