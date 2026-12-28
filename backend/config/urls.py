# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""
URL configuration for config project.
"""
from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from django.views.static import serve

from progress import views as progress_views
from .ctf_token import ctf_token_view

from .health import healthz, readyz


def serve_media(request, path):
    response = serve(request, path, document_root=settings.MEDIA_ROOT)

    response.headers.pop('X-Frame-Options', None)

    response['Access-Control-Allow-Origin'] = '*'
    return response

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('users.urls')),
    path('api/cohorts', include('cohorts.urls')),
    path('api/enrollments', include('enrollments.urls')),
    path('api/content/landing', include('content.urls')),
    # Batch routes
    path('api/batches', include('batches.urls')),
    path('api/admin/batches', include('batches.admin_urls')),
    # Curriculum routes
    path('api/curriculum', include('curriculum.urls')),
    path('api/admin/curriculum', include('curriculum.admin_urls')),
    # Progress & Profile routes
    path('api/progress', include('progress.urls')),
    path('api/profile', progress_views.profile_view, name='profile'),
    # Knowledge Base routes
    path('api/knowledge-base', include('knowledge_base.urls')),
    # Security / content-protection event logging
    path('api/security', include('security.urls')),
    # Device binding (single-device login) routes
    path('api/devices', include('devices.urls')),
    # Project Showcase routes
    path('api/showcase', include('showcase.urls')),
    # Sign-in for the CTF service, which serves /api/ctf/ itself
    path('api/ctf-token', ctf_token_view, name='ctf-token'),
    # CTF API (local dev: served by this process; prod: separate service)
    path('api/ctf', include('ctf.urls')),
    path('healthz', healthz, name='healthz'),
    path('readyz', readyz, name='readyz'),
]

if settings.DEBUG:
    urlpatterns += [
        path('media/<path:path>', serve_media, name='serve-media'),
    ]
