# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.urls import path

from .views import MyPublicProfileView, PublicProfileDetailView

urlpatterns = [
    path("me/public-profile/", MyPublicProfileView.as_view()),
    path("public/u/<str:handle>/", PublicProfileDetailView.as_view()),
]
