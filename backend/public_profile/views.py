# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.shortcuts import get_object_or_404
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from . import sections
from .models import PublicProfile
from .serializers import PublicProfileSettingsSerializer


def _default_handle(user):
    source = (getattr(user, "email", "") or user.get_username()).split("@")[0].lower()
    base = "".join(c for c in source if c.isalnum() or c in "_-").lstrip("_-")[:24]
    if len(base) < 3:
        base = f"{base or 'learner'}user"
    handle, n = base, 1
    while PublicProfile.objects.filter(handle=handle).exists():
        n += 1
        handle = f"{base}{n}"
    return handle


def _display_name(user, fallback):
    for attr in ("full_name", "name"):
        value = getattr(user, attr, "")
        if isinstance(value, str) and value.strip():
            return value.strip()
    getter = getattr(user, "get_full_name", None)
    if callable(getter):
        value = getter()
        if value and value.strip():
            return value.strip()
    return fallback


class MyPublicProfileView(APIView):
    """GET / PATCH the logged-in learner's sharing settings."""

    permission_classes = [IsAuthenticated]

    def _profile(self, request):
        profile, _ = PublicProfile.objects.get_or_create(
            user=request.user, defaults={"handle": _default_handle(request.user)}
        )
        return profile

    def get(self, request):
        return Response(PublicProfileSettingsSerializer(self._profile(request)).data)

    def patch(self, request):
        ser = PublicProfileSettingsSerializer(
            self._profile(request), data=request.data, partial=True
        )
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(ser.data)


class PublicProfileDetailView(APIView):
    """Public read. Only opted-in profiles and opted-in sections are returned."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, handle):
        # 404 (not 403) for private profiles so their existence isn't revealed.
        p = get_object_or_404(
            PublicProfile.objects.select_related("user"),
            handle=handle.lower(),
            is_public=True,
        )
        data = {
            "handle": p.handle,
            "name": _display_name(p.user, p.handle),
            "headline": p.headline,
        }
        if p.show_badges:
            data["badges"] = sections.get_badges(p.user)
        if p.show_streak:
            data["streak"] = sections.get_streak(p.user)
        if p.show_projects:
            data["projects"] = sections.get_projects(p.user)
        if p.show_certificates:
            data["certificates"] = sections.get_certificates(p.user)
        return Response(data)
