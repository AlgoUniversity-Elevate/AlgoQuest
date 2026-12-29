# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from datetime import date, time, timedelta

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APITestCase

from cohorts.models import Cohort
from enrollments.models import Enrollment
from mentorship.models import (
    MentorAvailabilityOverride,
    MentorAvailabilityRule,
    MentorProfile,
    MentorSession,
)
from mentorship.slots import compute_open_slots

User = get_user_model()


def make_user(n, **kw):
    return User.objects.create_user(
        username=f'u{n}@test.local',
        email=f'u{n}@test.local',
        password='Pass12345!',
        first_name=f'User{n}',
        last_name='Test',
        **kw,
    )


def make_cohort(slug='system-design', name='System Design Cohort'):
    return Cohort.objects.create(
        name=name,
        slug=slug,
        description='Cohort description',
        color='from-blue-500 to-indigo-500',
        image='http://localhost:8000/media/cohort.png',
        duration='10 weeks',
        level='Intermediate',
        start_date='2026-12-01',
        price=10000,
        original_price=15000,
        is_active=True,
    )


def next_weekday(target_weekday: int, days_ahead: int = 3) -> date:
    """Return a future date >= today + days_ahead whose weekday() == target_weekday."""
    d = timezone.localdate() + timedelta(days=days_ahead)
    while d.weekday() != target_weekday:
        d += timedelta(days=1)
    return d


class SlotComputationTests(APITestCase):
    def setUp(self):
        self.mentor_user = make_user(1)
        self.student = make_user(2)
        self.cohort = make_cohort()
        self.mentor = MentorProfile.objects.create(
            user=self.mentor_user,
            headline='Staff Engineer',
            timezone='Asia/Kolkata',
            default_session_duration_minutes=30,
            buffer_minutes=10,
            meeting_url='http://localhost:8000/meet/mentor1',
        )
        self.mentor.cohorts.add(self.cohort)

    def test_weekly_rule_and_overrides_and_buffer(self):
        # Monday 10:00-11:30 -> 3 slots of 30m: 10:00, 10:30, 11:00
        MentorAvailabilityRule.objects.create(
            mentor=self.mentor,
            day_of_week=0,
            start_time=time(10, 0),
            end_time=time(11, 30),
            slot_duration_minutes=30,
        )
        mon = next_weekday(0, days_ahead=3)
        slots = compute_open_slots(self.mentor, mon, mon)
        self.assertEqual(len(slots), 3)

        # Book the 10:00-10:30 slot -> with 10m buffer, 10:30-11:00 is also excluded; only 11:00 remains
        MentorSession.objects.create(
            mentor=self.mentor,
            student=self.student,
            cohort=self.cohort,
            start_time=slots[0]['start_time'],
            end_time=slots[0]['end_time'],
            topic='Design Review',
            status='scheduled',
        )
        remaining = compute_open_slots(self.mentor, mon, mon)
        self.assertEqual(len(remaining), 1)
        self.assertEqual(remaining[0]['start_time'], slots[2]['start_time'])

        # Full-day block removes all remaining slots
        MentorAvailabilityOverride.objects.create(
            mentor=self.mentor,
            date=mon,
            is_unavailable=True,
            reason='PTO',
        )
        self.assertEqual(compute_open_slots(self.mentor, mon, mon), [])

        # Extra availability override on Tuesday (which has no weekly rule) adds slots
        tue = mon + timedelta(days=1)
        MentorAvailabilityOverride.objects.create(
            mentor=self.mentor,
            date=tue,
            is_unavailable=False,
            start_time=time(14, 0),
            end_time=time(15, 0),
        )
        tue_slots = compute_open_slots(self.mentor, tue, tue)
        self.assertEqual(len(tue_slots), 2)


class MentorshipBookingAPITests(APITestCase):
    def setUp(self):
        self.mentor_user = make_user(10)
        self.student = make_user(11)
        self.student2 = make_user(12)
        self.outsider = make_user(13)
        self.cohort = make_cohort()

        Enrollment.objects.create(user=self.student, cohort=self.cohort, amount=10000, status='active')
        Enrollment.objects.create(user=self.student2, cohort=self.cohort, amount=10000, status='active')

        self.mentor = MentorProfile.objects.create(
            user=self.mentor_user,
            headline='Principal Architect',
            timezone='Asia/Kolkata',
            default_session_duration_minutes=30,
            buffer_minutes=0,
            meeting_url='http://localhost:8000/meet/arch',
        )
        self.mentor.cohorts.add(self.cohort)

        # Open slots on Wednesday 18:00-20:00 IST (4 slots)
        MentorAvailabilityRule.objects.create(
            mentor=self.mentor,
            day_of_week=2,
            start_time=time(18, 0),
            end_time=time(20, 0),
            slot_duration_minutes=30,
        )
        self.wed = next_weekday(2, days_ahead=3)

    def _get_slots(self):
        self.client.force_authenticate(self.student)
        res = self.client.get(
            f'/api/mentorship/mentors/{self.mentor.id}/slots',
            {'from': self.wed.isoformat(), 'to': self.wed.isoformat()},
        )
        self.assertEqual(res.status_code, 200)
        return res.data['slots']

    def test_requires_authentication(self):
        self.assertEqual(self.client.get('/api/mentorship/mentors').status_code, 401)
        self.assertEqual(self.client.get('/api/mentorship/sessions').status_code, 401)

    def test_unenrolled_student_cannot_book(self):
        slots = self._get_slots()
        self.client.force_authenticate(self.outsider)
        res = self.client.post(
            '/api/mentorship/sessions',
            {
                'mentor_id': self.mentor.id,
                'cohort_slug': self.cohort.slug,
                'start_time': slots[0]['start_time'],
                'end_time': slots[0]['end_time'],
                'topic': 'Mock Interview',
            },
            format='json',
        )
        self.assertEqual(res.status_code, 403)
        self.assertEqual(res.data['code'], 'enrollment_required')

    def test_booking_sends_calendar_invites_to_both_parties_and_prevents_double_booking(self):
        slots = self._get_slots()
        self.assertEqual(len(slots), 4)
        mail.outbox.clear()

        self.client.force_authenticate(self.student)
        res = self.client.post(
            '/api/mentorship/sessions',
            {
                'mentor_id': self.mentor.id,
                'cohort_slug': self.cohort.slug,
                'start_time': slots[0]['start_time'],
                'end_time': slots[0]['end_time'],
                'topic': 'Distributed Cache Design',
                'student_agenda': 'Review sharding strategy',
            },
            format='json',
        )
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.data['invites_sent'], 2)
        session_data = res.data['session']
        self.assertIn('calendar/render', session_data['google_calendar_url'])
        self.assertEqual(session_data['ics_sequence'], 0)

        # Both student and mentor received email with text/calendar .ics invite
        self.assertEqual(len(mail.outbox), 2)
        recipients = {m.to[0] for m in mail.outbox}
        self.assertEqual(recipients, {self.student.email, self.mentor_user.email})
        for email_msg in mail.outbox:
            self.assertEqual(len(email_msg.attachments), 1)
            filename, content, mimetype = email_msg.attachments[0]
            self.assertEqual(filename, 'invite.ics')
            self.assertIn('text/calendar', mimetype)
            self.assertIn('METHOD:REQUEST', content)
            self.assertIn('BEGIN:VEVENT', content)
            self.assertIn(self.student.email, content)
            self.assertIn(self.mentor_user.email, content)

        # Second student cannot double-book the exact same slot
        self.client.force_authenticate(self.student2)
        dup = self.client.post(
            '/api/mentorship/sessions',
            {
                'mentor_id': self.mentor.id,
                'cohort_slug': self.cohort.slug,
                'start_time': slots[0]['start_time'],
                'end_time': slots[0]['end_time'],
                'topic': 'Conflict attempt',
            },
            format='json',
        )
        self.assertEqual(dup.status_code, 409)
        self.assertEqual(dup.data['code'], 'slot_unavailable')

    def test_reschedule_and_cancel_send_updated_and_cancelled_invites(self):
        slots = self._get_slots()
        self.client.force_authenticate(self.student)
        booked = self.client.post(
            '/api/mentorship/sessions',
            {
                'mentor_id': self.mentor.id,
                'cohort_slug': self.cohort.slug,
                'start_time': slots[0]['start_time'],
                'end_time': slots[0]['end_time'],
                'topic': 'Career Guidance',
            },
            format='json',
        )
        session_id = booked.data['session']['id']

        # Reschedule to slot 1
        mail.outbox.clear()
        resched = self.client.post(
            f'/api/mentorship/sessions/{session_id}/reschedule',
            {'start_time': slots[1]['start_time'], 'end_time': slots[1]['end_time']},
            format='json',
        )
        self.assertEqual(resched.status_code, 200)
        self.assertEqual(resched.data['session']['ics_sequence'], 1)
        self.assertEqual(len(mail.outbox), 2)
        self.assertIn('SEQUENCE:1', mail.outbox[0].attachments[0][1])

        # Cancel session
        mail.outbox.clear()
        cancelled = self.client.post(
            f'/api/mentorship/sessions/{session_id}/cancel',
            {'reason': 'Schedule conflict'},
            format='json',
        )
        self.assertEqual(cancelled.status_code, 200)
        self.assertEqual(cancelled.data['session']['status'], 'cancelled')
        self.assertEqual(cancelled.data['session']['ics_sequence'], 2)
        self.assertEqual(len(mail.outbox), 2)
        self.assertIn('METHOD:CANCEL', mail.outbox[0].attachments[0][1])
        self.assertIn('STATUS:CANCELLED', mail.outbox[0].attachments[0][1])

        # Freed slot is bookable again
        slots_after = self._get_slots()
        self.assertEqual(len(slots_after), 4)

    def test_notes_feedback_and_authorization(self):
        slots = self._get_slots()
        self.client.force_authenticate(self.student)
        booked = self.client.post(
            '/api/mentorship/sessions',
            {
                'mentor_id': self.mentor.id,
                'cohort_slug': self.cohort.slug,
                'start_time': slots[0]['start_time'],
                'end_time': slots[0]['end_time'],
                'topic': 'Resume Review',
            },
            format='json',
        )
        sid = booked.data['session']['id']

        # Outsider cannot access session or ICS
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.get(f'/api/mentorship/sessions/{sid}').status_code, 403)
        self.assertEqual(self.client.get(f'/api/mentorship/sessions/{sid}/ics').status_code, 403)

        # Student updates student_notes & action_items, cannot update mentor_notes
        self.client.force_authenticate(self.student)
        self.assertEqual(
            self.client.patch(f'/api/mentorship/sessions/{sid}/notes', {'mentor_notes': 'hack'}, format='json').status_code,
            403,
        )
        ok_student = self.client.patch(
            f'/api/mentorship/sessions/{sid}/notes',
            {'student_notes': 'Great tips on impact bullets', 'action_items': ['Rewrite project 1']},
            format='json',
        )
        self.assertEqual(ok_student.status_code, 200)
        self.assertEqual(ok_student.data['session']['action_items'], ['Rewrite project 1'])

        # Mentor updates mentor_notes and marks completed
        self.client.force_authenticate(self.mentor_user)
        ok_mentor = self.client.patch(
            f'/api/mentorship/sessions/{sid}/notes',
            {'mentor_notes': 'Strong backend depth', 'status': 'completed'},
            format='json',
        )
        self.assertEqual(ok_mentor.status_code, 200)
        self.assertEqual(ok_mentor.data['session']['status'], 'completed')

        # Mentor cannot submit student feedback
        self.assertEqual(
            self.client.post(f'/api/mentorship/sessions/{sid}/feedback', {'rating': 5}, format='json').status_code,
            403,
        )

        # Student submits rating + feedback
        self.client.force_authenticate(self.student)
        fb = self.client.post(
            f'/api/mentorship/sessions/{sid}/feedback',
            {'rating': 5, 'feedback': 'Super helpful session!'},
            format='json',
        )
        self.assertEqual(fb.status_code, 200)
        self.assertEqual(fb.data['session']['student_rating'], 5)
        self.assertEqual(fb.data['session']['student_feedback'], 'Super helpful session!')

    def test_ics_download_and_subscription_feeds(self):
        slots = self._get_slots()
        self.client.force_authenticate(self.student)
        booked = self.client.post(
            '/api/mentorship/sessions',
            {
                'mentor_id': self.mentor.id,
                'cohort_slug': self.cohort.slug,
                'start_time': slots[0]['start_time'],
                'end_time': slots[0]['end_time'],
                'topic': 'SQL Indexing',
            },
            format='json',
        )
        sid = booked.data['session']['id']

        ics_res = self.client.get(f'/api/mentorship/sessions/{sid}/ics')
        self.assertEqual(ics_res.status_code, 200)
        self.assertIn('text/calendar', ics_res['Content-Type'])
        self.assertIn('BEGIN:VCALENDAR', ics_res.content.decode())

        # Mentor list returns student_calendar_feed_url
        mentors_res = self.client.get('/api/mentorship/mentors', {'cohort': self.cohort.slug})
        feed_url = mentors_res.data['student_calendar_feed_url']
        anon = self.client.__class__()
        feed_res = anon.get(feed_url)
        self.assertEqual(feed_res.status_code, 200)
        self.assertIn('SQL Indexing', feed_res.content.decode())

    def test_mentor_availability_and_overrides_management(self):
        self.client.force_authenticate(self.student)
        self.assertEqual(self.client.get('/api/mentorship/mentor/availability').status_code, 403)

        self.client.force_authenticate(self.mentor_user)
        upd = self.client.put(
            '/api/mentorship/mentor/availability',
            {
                'timezone': 'UTC',
                'buffer_minutes': 15,
                'rules': [
                    {'day_of_week': 4, 'start_time': '09:00:00', 'end_time': '11:00:00', 'slot_duration_minutes': 30, 'is_active': True},
                ],
            },
            format='json',
        )
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.data['mentor']['timezone'], 'UTC')
        self.assertEqual(len(upd.data['rules']), 1)

        ov = self.client.post(
            '/api/mentorship/mentor/overrides',
            {'date': (timezone.localdate() + timedelta(days=5)).isoformat(), 'is_unavailable': True, 'reason': 'Holiday'},
            format='json',
        )
        self.assertEqual(ov.status_code, 201)
        ov_id = ov.data['override']['id']
        self.assertEqual(self.client.delete(f'/api/mentorship/mentor/overrides/{ov_id}').status_code, 204)

    def test_send_session_reminders_command_is_idempotent(self):
        now = timezone.now()
        # Session in 6 hours -> should trigger 24h reminder
        s24 = MentorSession.objects.create(
            mentor=self.mentor,
            student=self.student,
            cohort=self.cohort,
            start_time=now + timedelta(hours=6),
            end_time=now + timedelta(hours=6, minutes=30),
            topic='Upcoming 24h',
            status='scheduled',
        )
        # Session in 30 mins -> should trigger 1h reminder
        s1 = MentorSession.objects.create(
            mentor=self.mentor,
            student=self.student2,
            cohort=self.cohort,
            start_time=now + timedelta(minutes=30),
            end_time=now + timedelta(minutes=60),
            topic='Upcoming 1h',
            status='scheduled',
        )
        mail.outbox.clear()
        call_command('send_session_reminders', verbosity=0)
        # 2 emails per session (student + mentor) = 4 emails total
        self.assertEqual(len(mail.outbox), 4)
        s24.refresh_from_db()
        s1.refresh_from_db()
        self.assertIsNotNone(s24.reminder_24h_sent_at)
        self.assertIsNotNone(s1.reminder_1h_sent_at)

        # Running again sends 0 duplicate reminders
        mail.outbox.clear()
        call_command('send_session_reminders', verbosity=0)
        self.assertEqual(len(mail.outbox), 0)

    def test_seed_mentors_command_is_idempotent(self):
        call_command('seed_mentors', verbosity=0)
        count1 = MentorProfile.objects.count()
        call_command('seed_mentors', verbosity=0)
        self.assertEqual(MentorProfile.objects.count(), count1)

    def test_edge_cases_same_time_reschedule_past_session_and_url_validation(self):
        slots = self._get_slots()
        self.client.force_authenticate(self.student)
        booked = self.client.post(
            '/api/mentorship/sessions',
            {
                'mentor_id': self.mentor.id,
                'cohort_slug': self.cohort.slug,
                'start_time': slots[0]['start_time'],
                'end_time': slots[0]['end_time'],
                'topic': 'UTF-8 Topic 🚀 — "Quotes", Semi;Colon & Line\nBreak ' + 'é' * 40,
            },
            format='json',
        )
        self.assertEqual(booked.status_code, 201)
        self.assertEqual(booked.data['invites_sent'], 2)
        sid = booked.data['session']['id']

        # Verify ICS properly escapes special chars and folds UTF-8 without corruption
        ics_res = self.client.get(f'/api/mentorship/sessions/{sid}/ics')
        ics_text = ics_res.content.decode('utf-8')
        self.assertIn('🚀', ics_text)
        self.assertIn('Semi\\;Colon', ics_text)

        # Rescheduling to the exact same slot is rejected with 400
        same = self.client.post(
            f'/api/mentorship/sessions/{sid}/reschedule',
            {'start_time': slots[0]['start_time'], 'end_time': slots[0]['end_time']},
            format='json',
        )
        self.assertEqual(same.status_code, 400)

        # Student cannot book a second mentor at the exact same overlapping time
        mentor2_user = make_user(99)
        mentor2 = MentorProfile.objects.create(user=mentor2_user, timezone='Asia/Kolkata', buffer_minutes=0)
        mentor2.cohorts.add(self.cohort)
        MentorAvailabilityRule.objects.create(
            mentor=mentor2, day_of_week=2, start_time=time(18, 0), end_time=time(20, 0), slot_duration_minutes=30
        )
        conflict = self.client.post(
            '/api/mentorship/sessions',
            {
                'mentor_id': mentor2.id,
                'cohort_slug': self.cohort.slug,
                'start_time': slots[0]['start_time'],
                'end_time': slots[0]['end_time'],
                'topic': 'Double booked student',
            },
            format='json',
        )
        self.assertEqual(conflict.status_code, 409)
        self.assertEqual(conflict.data['code'], 'student_conflict')

        # Past sessions cannot be rescheduled or cancelled
        past_session = MentorSession.objects.create(
            mentor=self.mentor,
            student=self.student,
            cohort=self.cohort,
            start_time=timezone.now() - timedelta(hours=2),
            end_time=timezone.now() - timedelta(hours=1, minutes=30),
            topic='Past Session',
            status='scheduled',
        )
        self.assertEqual(
            self.client.post(
                f'/api/mentorship/sessions/{past_session.id}/reschedule',
                {'start_time': slots[1]['start_time'], 'end_time': slots[1]['end_time']},
                format='json',
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.post(f'/api/mentorship/sessions/{past_session.id}/cancel', {}, format='json').status_code,
            400,
        )

        # Mentor cannot save a non-http(s) meeting_url (e.g., javascript: scheme)
        self.client.force_authenticate(self.mentor_user)
        bad_url = self.client.put(
            '/api/mentorship/mentor/availability',
            {'meeting_url': 'javascript:alert(1)'},
            format='json',
        )
        self.assertEqual(bad_url.status_code, 400)

        # Partial-day unavailable override blocks only the overlapping slot
        MentorAvailabilityOverride.objects.create(
            mentor=self.mentor,
            date=self.wed,
            is_unavailable=True,
            start_time=time(18, 30),
            end_time=time(19, 0),
            reason='Quick break',
        )
        remaining = self._get_slots()
        # 4 total - 1 booked (18:00) - 1 partial block (18:30) = 2 remaining
        self.assertEqual(len(remaining), 2)
