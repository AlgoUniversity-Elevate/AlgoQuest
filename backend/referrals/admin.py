# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib import admin

from .models import ReferralAttribution, ReferralCode, RewardLedgerEntry

admin.site.register(ReferralCode)
admin.site.register(ReferralAttribution)
admin.site.register(RewardLedgerEntry)
