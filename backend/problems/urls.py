# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.urls import path

from . import views

urlpatterns = [
    path('/cohort/<slug:cohort_slug>', views.problem_list, name='problems-list'),
    path('/cohort/<slug:cohort_slug>/sheets', views.sheet_list, name='problems-sheets'),
    path('/cohort/<slug:cohort_slug>/<slug:problem_slug>', views.problem_detail, name='problems-detail'),
    path('/cohort/<slug:cohort_slug>/<slug:problem_slug>/run', views.run_code, name='problems-run'),
    path('/cohort/<slug:cohort_slug>/<slug:problem_slug>/submit', views.submit_code, name='problems-submit'),
    path('/cohort/<slug:cohort_slug>/<slug:problem_slug>/submissions', views.submission_history, name='problems-submissions'),
    path('/submissions/<int:submission_id>', views.submission_detail, name='problems-submission-detail'),
]
