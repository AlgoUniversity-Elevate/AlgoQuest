# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.db.models import F
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response

from .models import Enrollment
from .serializers import EnrollmentSerializer, CreateEnrollmentSerializer
from analytics import events, track
from cohorts.models import Cohort
from payments.services import is_paid_cohort, payments_enabled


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

            if payments_enabled() and is_paid_cohort(cohort):
                return Response(
                    {'error': 'This cohort requires payment. Use the checkout flow to enroll.'},
                    status=status.HTTP_403_FORBIDDEN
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
