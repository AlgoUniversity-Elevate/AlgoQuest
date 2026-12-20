# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Protected media serving with Nginx X-Accel-Redirect in production."""
import mimetypes
import os

from django.conf import settings
from django.http import Http404, HttpResponse, HttpResponseForbidden
from django.utils._os import safe_join
from django.views.static import serve
from enrollments.models import Enrollment
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError


def _authenticate_request(request):
    """Return authenticated user via session or SimpleJWT Bearer token."""
    if getattr(request, 'user', None) and request.user.is_authenticated:
        return request.user

    jwt_auth = JWTAuthentication()
    try:
        auth_result = jwt_auth.authenticate(request)
    except (InvalidToken, TokenError):
        return None

    if auth_result is not None:
        user, _token = auth_result
        return user
    return None


def _is_authorized_for_media(user):
    """Allow staff/superusers or students with an active/completed enrollment."""
    if user.is_staff or user.is_superuser:
        return True
    return Enrollment.objects.filter(
        user=user,
        status__in=['active', 'completed'],
    ).exists()


def serve_media(request, path):
    """
    Serve uploaded media (notes/videos) only to authenticated, enrolled users.
    - Production (DEBUG=False): delegates file streaming to Nginx via X-Accel-Redirect.
    - Development (DEBUG=True): serves directly from MEDIA_ROOT.
    """
    user = _authenticate_request(request)
    if user is None:
        return HttpResponse('Authentication required.', status=401)

    if not _is_authorized_for_media(user):
        return HttpResponseForbidden('Active enrollment required.')

    try:
        full_path = safe_join(str(settings.MEDIA_ROOT), path)
    except ValueError as exc:
        raise Http404('Invalid media path.') from exc

    if not os.path.isfile(full_path):
        raise Http404('Media file not found.')

    if settings.DEBUG:
        response = serve(request, path, document_root=settings.MEDIA_ROOT)
    else:
        content_type, _ = mimetypes.guess_type(full_path)
        response = HttpResponse(content_type=content_type or 'application/octet-stream')
        rel_path = os.path.relpath(full_path, str(settings.MEDIA_ROOT)).replace('\\', '/')
        response['X-Accel-Redirect'] = f'/protected_media/{rel_path}'

    response['X-Frame-Options'] = 'SAMEORIGIN'
    response['Content-Security-Policy'] = "frame-ancestors 'self'"
    response['X-Content-Type-Options'] = 'nosniff'
    response.headers.pop('Access-Control-Allow-Origin', None)

    return response
