from django.urls import path

from . import views

urlpatterns = [
    path('/status', views.certificate_status, name='certificate-status'),
    path('/submit', views.submit_certificate_request, name='certificate-submit'),
    path('/verify/<str:verification_id>', views.verify_certificate, name='certificate-verify'),
    path('/<str:verification_id>/download', views.download_certificate, name='certificate-download'),
]
