# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0

from django.urls import path

from .views import business_dashboard


urlpatterns = [
    path(
        "business",
        business_dashboard,
        name="business-dashboard",
    ),
]
