# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import secrets
import string

from django.conf import settings
from django.db import models

CODE_ALPHABET = string.ascii_uppercase + string.digits
CODE_LENGTH = 8


def generate_referral_code():
    return ''.join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))


class ReferralCode(models.Model):
    """Unique referral code assigned to a student."""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='referral_code',
    )
    code = models.CharField(max_length=16, unique=True, db_index=True, default=generate_referral_code)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'referral_codes'

    def __str__(self):
        return f"{self.user.email} ({self.code})"


class ReferralAttribution(models.Model):
    """Links a newly signed-up user to the student who referred them."""
    STATUS_CHOICES = [
        ('attributed', 'Attributed'),
        ('converted', 'Converted'),
        ('blocked', 'Blocked'),
    ]

    referred_user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='referral_attribution',
    )
    referrer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='referrals_made',
    )
    code_used = models.CharField(max_length=16, db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='attributed')
    abuse_reason = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    converted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'referral_attributions'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.referrer.email} -> {self.referred_user.email} ({self.status})"


class RewardLedgerEntry(models.Model):
    """Append-only reward ledger. OneToOneField on attribution guarantees
    each referred paid enrollment credits the referrer exact once."""
    STATUS_CHOICES = [
        ('credited', 'Credited'),
        ('reversed', 'Reversed'),
    ]

    referrer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='referral_rewards',
    )
    attribution = models.OneToOneField(
        ReferralAttribution,
        on_delete=models.CASCADE,
        related_name='reward_entry',
    )
    enrollment = models.ForeignKey(
        'enrollments.Enrollment',
        on_delete=models.PROTECT,
        related_name='referral_rewards',
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=10, default='INR')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='credited')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'referral_reward_ledger'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.referrer.email}: +{self.amount} {self.currency} ({self.status})"
