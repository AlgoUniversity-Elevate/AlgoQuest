# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.urls import path

from . import views

urlpatterns = [
    path('/order', views.create_order, name='payment-order'),
    path('/verify', views.verify_payment, name='payment-verify'),
    path('/webhook', views.razorpay_webhook, name='payment-webhook'),
]
