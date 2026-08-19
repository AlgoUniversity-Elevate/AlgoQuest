"""
URL configuration for config project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.views.static import serve
from payments import views as payments_views
from progress import views as progress_views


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
    # Payment routes
    path('api/order', payments_views.create_order, name='create-order'),
    path('api/payment/verify', payments_views.verify_payment, name='verify-payment'),
    # Progress & Profile routes
    path('api/progress', include('progress.urls')),
    path('api/profile', progress_views.profile_view, name='profile'),
    path('api/profile/weekly-recap', progress_views.weekly_recap_view, name='weekly-recap'),
    path(
        'api/profile/weekly-recap/generate', progress_views.generate_weekly_recap_view,
        name='weekly-recap-generate',
    ),
    # Knowledge Base routes
    path('api/knowledge-base', include('knowledge_base.urls')),
    # Security / content-protection event logging
    path('api/security', include('security.urls')),
    # Device binding (single-device login) routes
    path('api/devices', include('devices.urls')),
    # Project Showcase routes
    path('api/showcase', include('showcase.urls')),
]

if settings.DEBUG:
    urlpatterns += [
        path('media/<path:path>', serve_media, name='serve-media'),
    ]
