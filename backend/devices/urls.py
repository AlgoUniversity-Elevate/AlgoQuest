# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.urls import path

from . import views

urlpatterns = [
    path('/sessions', views.my_sessions, name='my-sessions'),
    path('/sessions/revoke-all', views.revoke_all_sessions, name='revoke-all-sessions'),
    path('/sessions/<int:device_id>', views.revoke_session, name='revoke-session'),
    path('/transfer-requests', views.submit_transfer_request, name='submit-transfer-request'),
    path('/transfer-requests/mine', views.my_transfer_requests, name='my-transfer-requests'),
]
