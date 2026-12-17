# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.urls import path

from . import admin_views

urlpatterns = [
    path("/cost-dashboard", admin_views.admin_cost_dashboard, name="admin-ai-cost-dashboard"),
    path("/config", admin_views.admin_ai_config, name="admin-ai-config"),
]
