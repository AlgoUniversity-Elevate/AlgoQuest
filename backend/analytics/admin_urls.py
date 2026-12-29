from django.urls import path
from . import views

urlpatterns = [
    path('/<slug:cohort_slug>', views.admin_cohort_analytics, name='admin-cohort-analytics'),
    path('/<slug:cohort_slug>/export', views.admin_cohort_analytics_export_csv, name='admin-cohort-analytics-export'),
]
