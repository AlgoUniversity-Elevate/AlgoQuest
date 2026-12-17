# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.urls import re_path
from . import views

urlpatterns = [
    re_path(r'^/?$', views.admin_refund_list, name='admin-refund-list'),
    re_path(r'^/(?P<refund_id>\d+)/approve/?$', views.admin_refund_approve, name='admin-refund-approve'),
    re_path(r'^/(?P<refund_id>\d+)/reject/?$', views.admin_refund_reject, name='admin-refund-reject'),
]
