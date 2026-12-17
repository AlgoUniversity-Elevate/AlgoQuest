# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.db.models import F
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny
from rest_framework.response import Response

from . import refunds as refund_service
from .models import Enrollment, Refund
from .serializers import EnrollmentSerializer, CreateEnrollmentSerializer, RefundSerializer
from analytics import events, track
from cohorts.models import Cohort


@api_view(['GET', 'POST'])
def enrollments_view(request):
    """List user's enrollments or create a new enrollment."""
    if request.method == 'GET':
        if not request.user.is_authenticated:
            return Response({'error': 'Not authenticated'}, status=status.HTTP_401_UNAUTHORIZED)

        enrollments = Enrollment.objects.filter(user=request.user)
        return Response({
            'enrollments': EnrollmentSerializer(enrollments, many=True).data
        })

    elif request.method == 'POST':
        if not request.user.is_authenticated:
            return Response({'error': 'Not authenticated'}, status=status.HTTP_401_UNAUTHORIZED)

        serializer = CreateEnrollmentSerializer(data=request.data)
        if serializer.is_valid():
            cohort_id = serializer.validated_data['cohortId']

            # cohortId can be either a slug or numeric ID
            try:
                # Only active cohorts are open for self-enrollment.
                active = Cohort.objects.filter(is_active=True)
                if cohort_id.isdigit():
                    cohort = active.get(id=cohort_id)
                else:
                    cohort = active.get(slug=cohort_id)
            except Cohort.DoesNotExist:
                return Response(
                    {'error': 'Cohort not found'},
                    status=status.HTTP_404_NOT_FOUND
                )

            # Check if already enrolled
            if Enrollment.objects.filter(user=request.user, cohort=cohort).exists():
                return Response(
                    {'error': 'Already enrolled in this cohort'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            enrollment = Enrollment.objects.create(
                user=request.user,
                cohort=cohort,
                amount=0,
                status='active'
            )

            # Increment enrolled count
            Cohort.objects.filter(pk=cohort.pk).update(enrolled_count=F('enrolled_count') + 1)

            track(
                events.ENROLLMENT_CREATED,
                user=request.user,
                request=request,
                properties={
                    'cohort_id': cohort.id,
                    'cohort_slug': cohort.slug,
                },
                groups={'cohort': cohort.slug},
            )
            return Response({
                'enrollment': EnrollmentSerializer(enrollment).data
            }, status=status.HTTP_201_CREATED)

        return Response({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([AllowAny])
def enrollment_check(request):
    """Check if user is enrolled in a specific cohort."""
    cohort_id = request.query_params.get('cohortId')

    if not cohort_id:
        return Response(
            {'error': 'cohortId is required'},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not request.user.is_authenticated:
        return Response({
            'enrolled': False,
            'authenticated': False,
        })

    # cohortId can be either a slug or numeric ID
    try:
        if cohort_id.isdigit():
            cohort = Cohort.objects.get(id=cohort_id)
        else:
            cohort = Cohort.objects.get(slug=cohort_id)
    except Cohort.DoesNotExist:
        return Response({
            'enrolled': False,
            'authenticated': True,
        })

    try:
        enrollment = Enrollment.objects.get(user=request.user, cohort=cohort)
        return Response({
            'enrolled': True,
            'authenticated': True,
            'enrollment': EnrollmentSerializer(enrollment).data,
        })
    except Enrollment.DoesNotExist:
        return Response({
            'enrolled': False,
            'authenticated': True,
        })


def _refund_error_response(exc):
    return Response({'error': str(exc), 'code': exc.code}, status=exc.http_status)


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def enrollment_refund(request, enrollment_id):
    """GET: refund eligibility for the user's enrollment. POST: request a refund."""
    try:
        enrollment = Enrollment.objects.select_related('cohort').get(
            pk=enrollment_id, user=request.user
        )
    except Enrollment.DoesNotExist:
        return Response({'error': 'Enrollment not found'}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        e = refund_service.check_eligibility(enrollment)
        return Response({
            'eligible': e.eligible,
            'reason': e.reason,
            'progressPercent': e.progress_percent,
            'daysLeft': e.days_left,
            'windowDays': enrollment.cohort.refund_window_days,
            'maxProgressPercent': enrollment.cohort.refund_max_progress_percent,
        })

    try:
        refund = refund_service.request_refund(
            enrollment, reason=request.data.get('reason', ''), request=request
        )
    except refund_service.RefundError as exc:
        return _refund_error_response(exc)
    return Response({'refund': RefundSerializer(refund).data}, status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_refunds(request):
    qs = Refund.objects.filter(user=request.user).select_related('enrollment__cohort', 'user', 'reviewed_by')
    return Response({'refunds': RefundSerializer(qs, many=True).data})


@api_view(['GET'])
@permission_classes([IsAdminUser])
def admin_refund_list(request):
    qs = Refund.objects.select_related('enrollment__cohort', 'user', 'reviewed_by')
    status_filter = request.query_params.get('status')
    if status_filter:
        qs = qs.filter(status=status_filter)
    return Response({'refunds': RefundSerializer(qs, many=True).data})


def _decide(request, refund_id, action):
    try:
        refund = action(refund_id, request.user, note=request.data.get('note', ''), request=request)
    except Refund.DoesNotExist:
        return Response({'error': 'Refund not found'}, status=status.HTTP_404_NOT_FOUND)
    except refund_service.RefundError as exc:
        return _refund_error_response(exc)
    return Response({'refund': RefundSerializer(refund).data})


@api_view(['POST'])
@permission_classes([IsAdminUser])
def admin_refund_approve(request, refund_id):
    return _decide(request, refund_id, refund_service.approve_refund)


@api_view(['POST'])
@permission_classes([IsAdminUser])
def admin_refund_reject(request, refund_id):
    return _decide(request, refund_id, refund_service.reject_refund)
