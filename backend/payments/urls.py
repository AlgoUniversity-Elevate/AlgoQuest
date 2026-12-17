# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.urls import re_path

from . import views

urlpatterns = [
    re_path(r'^/webhook/?$', views.razorpay_webhook, name='razorpay-webhook'),
]
