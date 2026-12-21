# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Idempotent seed command for sample 1:1 mentors and weekly availability rules."""

from datetime import time

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from cohorts.models import Cohort
from mentorship.models import MentorAvailabilityRule, MentorProfile

User = get_user_model()

SAMPLE_MENTORS = [
    {
        'email': 'mentor.sysdesign@example.com',
        'first_name': 'Aarav',
        'last_name': 'Mehta',
        'headline': 'Staff Engineer · Distributed Systems & System Design',
        'bio': '10+ years building high-throughput backend systems. Happy to review architecture, mock interviews, and career transitions.',
        'expertise_tags': ['System Design', 'Distributed Systems', 'Mock Interviews', 'Backend'],
        'meeting_url': '',
        'days': [0, 2, 4],  # Mon, Wed, Fri
        'start': time(18, 0),
        'end': time(21, 0),
    },
    {
        'email': 'mentor.dsa@example.com',
        'first_name': 'Priya',
        'last_name': 'Sharma',
        'headline': 'Senior Software Engineer · Algorithms & Interview Prep',
        'bio': 'Competitive programmer and hiring committee interviewer. Book a 1:1 for DSA debugging, problem-solving strategy, or resume reviews.',
        'expertise_tags': ['DSA', 'Graphs & DP', 'Resume Review', 'Interview Prep'],
        'meeting_url': '',
        'days': [1, 3, 5],  # Tue, Thu, Sat
        'start': time(17, 0),
        'end': time(20, 0),
    },
]


class Command(BaseCommand):
    help = 'Seed sample mentors and weekly availability rules for local development.'

    def handle(self, *args, **options):
        cohorts = list(Cohort.objects.filter(is_active=True))
        created_count = 0

        for spec in SAMPLE_MENTORS:
            user, user_created = User.objects.get_or_create(
                email=spec['email'],
                defaults={
                    'username': spec['email'],
                    'first_name': spec['first_name'],
                    'last_name': spec['last_name'],
                },
            )
            if user_created:
                user.set_unusable_password()
                user.save(update_fields=['password'])

            profile, profile_created = MentorProfile.objects.get_or_create(
                user=user,
                defaults={
                    'headline': spec['headline'],
                    'bio': spec['bio'],
                    'expertise_tags': spec['expertise_tags'],
                    'timezone': 'Asia/Kolkata',
                    'default_session_duration_minutes': 30,
                    'buffer_minutes': 10,
                    'meeting_url': spec['meeting_url'],
                    'is_active': True,
                },
            )
            if profile_created:
                created_count += 1
            if cohorts:
                profile.cohorts.add(*cohorts)

            if not profile.availability_rules.exists():
                for day in spec['days']:
                    MentorAvailabilityRule.objects.create(
                        mentor=profile,
                        day_of_week=day,
                        start_time=spec['start'],
                        end_time=spec['end'],
                        slot_duration_minutes=30,
                        is_active=True,
                    )

        self.stdout.write(
            self.style.SUCCESS(
                f'Seeded mentors ({created_count} newly created, {len(SAMPLE_MENTORS)} total configured).'
            )
        )
