# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Short-lived token that signs a logged-in user into the CTF service.

The claim names are a contract with that service (``accounts/authentication.py``
in the CTF repository): change them together.
"""
from datetime import timedelta

import jwt
from django.conf import settings
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from enrollments.models import Enrollment


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def ctf_token_view(request):
    if not settings.CTF_JWT_SECRET:
        return Response({'error': 'The CTF service is not configured.'}, status=503)
    user = request.user
    cohorts = Enrollment.objects.filter(
        user=user, status__in=['active', 'completed']
    ).values_list('cohort__slug', flat=True)
    lifetime = settings.CTF_TOKEN_LIFETIME_SECONDS
    token = jwt.encode({
        'iss': 'algoquest',
        'aud': 'ctf',
        'exp': timezone.now() + timedelta(seconds=lifetime),
        'sub': str(user.pk),
        # Public display name - never the full email address.
        'name': (user.first_name or user.email.split('@')[0] or 'player').strip(),
        'is_staff': user.is_staff,
        'cohorts': sorted(set(cohorts)),
    }, settings.CTF_JWT_SECRET, algorithm='HS256')
    return Response({'token': token, 'expires_in': lifetime})
