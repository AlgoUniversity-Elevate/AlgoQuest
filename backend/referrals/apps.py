# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.apps import AppConfig


class ReferralsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'referrals'

    def ready(self):
        from django.db.models.signals import post_save
        from enrollments.models import Enrollment
        from .services import credit_referral_for_paid_enrollment

        def handle_enrollment_saved(sender, instance, **kwargs):
            credit_referral_for_paid_enrollment(instance)

        post_save.connect(
            handle_enrollment_saved,
            sender=Enrollment,
            dispatch_uid='referrals_credit_paid_enrollment',
        )
