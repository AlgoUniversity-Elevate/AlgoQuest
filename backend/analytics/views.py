import csv
from django.http import HttpResponse
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response

from cohorts.models import Cohort
from .services import get_cohort_analytics


@api_view(['GET'])
@permission_classes([IsAdminUser])
def admin_cohort_analytics(request, cohort_slug):
    try:
        cohort = Cohort.objects.get(slug=cohort_slug)
    except Cohort.DoesNotExist:
        return Response({'error': 'Cohort not found'}, status=status.HTTP_404_NOT_FOUND)

    try:
        days = max(1, min(int(request.query_params.get('days', 30)), 365))
    except ValueError:
        days = 30

    return Response(get_cohort_analytics(cohort, days=days))


@api_view(['GET'])
@permission_classes([IsAdminUser])
def admin_cohort_analytics_export_csv(request, cohort_slug):
    try:
        cohort = Cohort.objects.get(slug=cohort_slug)
    except Cohort.DoesNotExist:
        return Response({'error': 'Cohort not found'}, status=status.HTTP_404_NOT_FOUND)

    data = get_cohort_analytics(cohort)
    mcq_map = {row['lesson_id']: row['miss_rate'] for row in data['mcq_difficulty']}

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{cohort.slug}-analytics.csv"'
    writer = csv.writer(response)
    writer.writerow([
        'Module',
        'Lesson',
        'Started',
        'Completed',
        'Drop-off Count',
        'Drop-off Rate (%)',
        'Avg Time (s)',
        'MCQ Miss Rate (%)',
    ])
    for row in data['completion_funnel']:
        writer.writerow([
            row['module_title'],
            row['lesson_title'],
            row['started'],
            row['completed'],
            row['drop_off_count'],
            row['drop_off_rate'],
            row['avg_time_seconds'],
            mcq_map.get(row['lesson_id'], ''),
        ])
    return response
