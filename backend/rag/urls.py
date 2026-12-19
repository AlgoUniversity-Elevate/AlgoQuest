# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.urls import path

from . import views

urlpatterns = [
    path('/<slug:cohort_slug>/ask', views.ask_lesson_assistant, name='rag-ask'),
]
