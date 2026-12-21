# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response

from analytics import events, track

from .models import ProjectSubmission
from .serializers import (
    ProjectSubmissionListSerializer,
    ProjectSubmitSerializer,
    ProjectFeedbackCreateSerializer,
)


@api_view(['GET'])
@permission_classes([AllowAny])
def wall_list(request):
    """Return all approved projects on the wall, optionally filtered by cohort slug."""
    qs = ProjectSubmission.objects.filter(status=ProjectSubmission.STATUS_APPROVED).select_related('cohort').prefetch_related('feedback__author')

    cohort_slug = request.query_params.get('cohort')
    if cohort_slug:
        qs = qs.filter(cohort__slug=cohort_slug)

    data = ProjectSubmissionListSerializer(qs, many=True).data
    return Response({'projects': data})


@api_view(['GET'])
@permission_classes([AllowAny])
def wall_detail(request, pk):
    """Return a single approved project by id."""
    try:
        project = ProjectSubmission.objects.select_related('cohort').prefetch_related('feedback__author').get(
            pk=pk, status=ProjectSubmission.STATUS_APPROVED
        )
    except ProjectSubmission.DoesNotExist:
        return Response({'error': 'Project not found.'}, status=404)

    return Response({'project': ProjectSubmissionListSerializer(project).data})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def submit_project(request):
    """Submit a project to the showcase. Blocked if user already has a pending submission."""
    serializer = ProjectSubmitSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({'errors': serializer.errors}, status=400)

    github_url = serializer.validated_data.get('project_github_url', '')
    duplicate = ProjectSubmission.objects.filter(
        user=request.user,
        project_github_url=github_url,
        status__in=[ProjectSubmission.STATUS_PENDING, ProjectSubmission.STATUS_APPROVED],
    ).exists()
    if duplicate:
        return Response(
            {'error': 'You already have a submission with this GitHub URL that is pending or approved.'},
            status=400,
        )

    submission = serializer.save(user=request.user)
    track(events.SHOWCASE_PROJECT_SUBMITTED, user=request.user, request=request, properties={'submission_id': submission.id})
    return Response(
        {'message': 'Project submitted successfully! It will appear on the wall after review.', 'id': submission.id},
        status=201,
    )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_submission(request):
    """Return the current user's latest submission status."""
    submission = ProjectSubmission.objects.filter(user=request.user).order_by('-submitted_at').first()
    if not submission:
        return Response({'submission': None})

    return Response({
        'submission': {
            'id': submission.id,
            'project_title': submission.project_title,
            'status': submission.status,
            'submitted_at': submission.submitted_at,
        }
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_feedback(request, pk):
    """Add mentor feedback to a project. Staff only."""
    if not request.user.is_staff:
        return Response({'error': 'Only mentors can leave feedback.'}, status=403)

    try:
        project = ProjectSubmission.objects.get(pk=pk, status=ProjectSubmission.STATUS_APPROVED)
    except ProjectSubmission.DoesNotExist:
        return Response({'error': 'Project not found.'}, status=404)

    serializer = ProjectFeedbackCreateSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({'errors': serializer.errors}, status=400)

    feedback = serializer.save(project=project, author=request.user)
    track(events.SHOWCASE_FEEDBACK_ADDED, user=request.user, request=request, properties={'project_id': project.pk})

    from .serializers import ProjectFeedbackSerializer
    return Response({'feedback': ProjectFeedbackSerializer(feedback).data}, status=201)
