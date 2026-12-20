# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0

from django.views.decorators.cache import never_cache
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
)
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.settings import api_settings

from .serializers import AnalyticsFilterSerializer
from .services import get_business_analytics


@never_cache
@api_view(["GET"])
@authentication_classes([
    *api_settings.DEFAULT_AUTHENTICATION_CLASSES,
    SessionAuthentication,
])
@permission_classes([IsAdminUser])
def business_dashboard(request):
    """Return business metrics for authorized staff."""

    serializer = AnalyticsFilterSerializer(
        data=request.query_params
    )

    serializer.is_valid(raise_exception=True)

    filters = serializer.validated_data

    data = get_business_analytics(**filters)

    return Response({
        "filters": filters,
        **data,
    })
