# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.conf import settings
from django.db.models import Sum
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import ReferralAttribution, RewardLedgerEntry
from .serializers import ReferralAttributionSerializer, RewardLedgerEntrySerializer
from .services import get_or_create_referral_code


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def referral_summary_view(request):
    """Return the authenticated student's referral code, tracked link, stats, and reward ledger."""
    code_obj = get_or_create_referral_code(request.user)
    attributions = ReferralAttribution.objects.filter(referrer=request.user).select_related('referred_user')
    rewards = RewardLedgerEntry.objects.filter(referrer=request.user)
    total_credited = rewards.filter(status='credited').aggregate(total=Sum('amount'))['total'] or 0

    frontend_url = getattr(settings, 'FRONTEND_URL', '').rstrip('/')
    referral_link = f"{frontend_url}/signup?ref={code_obj.code}" if frontend_url else f"/signup?ref={code_obj.code}"

    return Response({
        'code': code_obj.code,
        'referral_link': referral_link,
        'stats': {
            'total_referrals': attributions.count(),
            'converted_referrals': attributions.filter(status='converted').count(),
            'total_rewards_credited': str(total_credited),
        },
        'referrals': ReferralAttributionSerializer(attributions, many=True).data,
        'ledger': RewardLedgerEntrySerializer(rewards, many=True).data,
    })
