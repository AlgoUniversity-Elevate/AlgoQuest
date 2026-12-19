from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from ctf.models import CTFEvent, Challenge, Hint, Solve, Submission, Team, TeamMember
from ctf.scoring import build_scoreboard

User = get_user_model()


def make_user(n, **kw):
    return User.objects.create_user(username=f'u{n}@x.com', email=f'u{n}@x.com', password='Pass12345!', first_name=f'P{n}', **kw)


def make_challenge(event, flag='AQ{ok}', **kw):
    defaults = dict(title='C', category='web', description='d', points=100, is_published=True)
    defaults.update(kw)
    ch = Challenge(event=event, **defaults)
    ch.set_flag(flag)
    ch.save()
    return ch


class ChallengeModelTests(APITestCase):
    def setUp(self):
        self.event = CTFEvent.objects.create(slug='p', title='P', kind='practice', is_published=True)

    def test_flag_is_hashed_and_checked(self):
        ch = make_challenge(self.event, flag='AQ{Secret}')
        self.assertNotIn('Secret', ch.flag_hash)
        self.assertTrue(ch.check_flag('AQ{Secret}'))
        self.assertTrue(ch.check_flag('  AQ{Secret}\n'))
        self.assertFalse(ch.check_flag('aq{secret}'))

    def test_case_insensitive_flag(self):
        ch = make_challenge(self.event, flag='AQ{Secret}', case_sensitive=False)
        self.assertTrue(ch.check_flag('aq{SECRET}'))

    def test_static_and_dynamic_scoring(self):
        static = make_challenge(self.event, points=100, decay=0)
        self.assertEqual(static.value_for(50), 100)
        dyn = make_challenge(self.event, points=500, min_points=100, decay=10)
        self.assertEqual(dyn.value_for(0), 500)
        self.assertEqual(dyn.value_for(1), 500)  # first solver keeps full value
        self.assertLess(dyn.value_for(5), 500)
        self.assertEqual(dyn.value_for(11), 100)
        self.assertEqual(dyn.value_for(1000), 100)  # clamped at minimum


class PracticeFlowTests(APITestCase):
    def setUp(self):
        self.event = CTFEvent.objects.create(slug='practice', title='Practice', kind='practice', team_mode='solo', is_published=True)
        self.ch = make_challenge(self.event, flag='AQ{win}')
        self.user = make_user(1)
        self.base = '/api/ctf/events/practice'

    def test_requires_auth_for_challenges(self):
        self.assertEqual(self.client.get(f'{self.base}/challenges').status_code, 401)

    def test_public_event_list_and_unpublished_hidden(self):
        CTFEvent.objects.create(slug='secret', title='S', is_published=False)
        r = self.client.get('/api/ctf/events')
        self.assertEqual([e['slug'] for e in r.data['events']], ['practice'])
        self.assertEqual(self.client.get('/api/ctf/events/secret').status_code, 404)

    def test_solve_flow_and_flag_never_leaks(self):
        self.client.force_authenticate(self.user)
        r = self.client.get(f'{self.base}/challenges')
        self.assertEqual(r.status_code, 200)
        self.assertNotIn('flag', str(r.data).lower().replace('flag_', ''))
        d = self.client.get(f'{self.base}/challenges/{self.ch.id}')
        self.assertNotIn('flag_hash', str(d.data))
        bad = self.client.post(f'{self.base}/challenges/{self.ch.id}/submit', {'flag': 'nope'}, format='json')
        self.assertEqual(bad.data['status'], 'incorrect')
        good = self.client.post(f'{self.base}/challenges/{self.ch.id}/submit', {'flag': 'AQ{win}'}, format='json')
        self.assertEqual(good.data['status'], 'correct')
        self.assertTrue(good.data['first_blood'])
        again = self.client.post(f'{self.base}/challenges/{self.ch.id}/submit', {'flag': 'AQ{win}'}, format='json')
        self.assertEqual(again.data['status'], 'already_solved')
        self.assertEqual(Solve.objects.count(), 1)
        self.assertEqual(Submission.objects.count(), 2)  # raw flag never stored
        self.assertFalse(Submission.objects.filter(flag_digest='AQ{win}').exists())

    def test_first_blood_only_for_first_team(self):
        self.client.force_authenticate(self.user)
        self.client.post(f'{self.base}/challenges/{self.ch.id}/submit', {'flag': 'AQ{win}'}, format='json')
        u2 = make_user(2)
        self.client.force_authenticate(u2)
        r = self.client.post(f'{self.base}/challenges/{self.ch.id}/submit', {'flag': 'AQ{win}'}, format='json')
        self.assertFalse(r.data['first_blood'])

    def test_validation_and_rate_limit(self):
        self.client.force_authenticate(self.user)
        url = f'{self.base}/challenges/{self.ch.id}/submit'
        self.assertEqual(self.client.post(url, {'flag': ''}, format='json').status_code, 400)
        self.assertEqual(self.client.post(url, {'flag': 'x' * 300}, format='json').status_code, 400)
        for _ in range(8):
            self.assertEqual(self.client.post(url, {'flag': 'wrong'}, format='json').status_code, 200)
        self.assertEqual(self.client.post(url, {'flag': 'AQ{win}'}, format='json').status_code, 429)

    def test_max_attempts(self):
        ch = make_challenge(self.event, flag='AQ{x}', max_attempts=2)
        self.client.force_authenticate(self.user)
        url = f'{self.base}/challenges/{ch.id}/submit'
        self.client.post(url, {'flag': 'a'}, format='json')
        self.client.post(url, {'flag': 'b'}, format='json')
        self.assertEqual(self.client.post(url, {'flag': 'AQ{x}'}, format='json').status_code, 403)

    def test_unpublished_and_unreleased_challenges_hidden(self):
        hidden = make_challenge(self.event, title='H', is_published=False)
        later = make_challenge(self.event, title='L', release_at=timezone.now() + timedelta(days=1))
        self.client.force_authenticate(self.user)
        ids = [c['id'] for c in self.client.get(f'{self.base}/challenges').data['challenges']]
        self.assertNotIn(hidden.id, ids)
        self.assertNotIn(later.id, ids)
        self.assertEqual(self.client.get(f'{self.base}/challenges/{hidden.id}').status_code, 404)


class CompetitionTests(APITestCase):
    def setUp(self):
        now = timezone.now()
        self.event = CTFEvent.objects.create(
            slug='comp', title='Comp', kind='competition', team_mode='team', max_team_size=2,
            starts_at=now - timedelta(hours=1), ends_at=now + timedelta(hours=5), is_published=True)
        self.ch = make_challenge(self.event, flag='AQ{c}', points=100)
        self.base = '/api/ctf/events/comp'
        self.a, self.b, self.c = make_user(1), make_user(2), make_user(3)

    def _create_team(self, user, name='Alpha'):
        self.client.force_authenticate(user)
        return self.client.post(f'{self.base}/register', {'action': 'create', 'name': name}, format='json')

    def _create_score_team(self, name, *users):
        team = Team.objects.create(
            event=self.event,
            name=name,
            captain=users[0],
            is_solo=len(users) == 1,
        )
        TeamMember.objects.bulk_create([
            TeamMember(event=self.event, team=team, user=user)
            for user in users
        ])
        return team

    def test_must_register_before_playing(self):
        self.client.force_authenticate(self.a)
        r = self.client.get(f'{self.base}/challenges')
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.data['code'], 'not_registered')

    def test_team_create_join_full_and_duplicate(self):
        r = self._create_team(self.a)
        self.assertEqual(r.status_code, 201)
        code = r.data['my_team']['invite_code']
        self.assertEqual(self._create_team(self.a, 'Other').status_code, 400)  # already registered
        self.client.force_authenticate(self.b)
        self.assertEqual(self.client.post(f'{self.base}/register', {'action': 'join', 'invite_code': 'bad'}, format='json').status_code, 404)
        self.assertEqual(self.client.post(f'{self.base}/register', {'action': 'join', 'invite_code': code}, format='json').status_code, 201)
        self.client.force_authenticate(self.c)
        full = self.client.post(f'{self.base}/register', {'action': 'join', 'invite_code': code}, format='json')
        self.assertEqual(full.data['code'], 'team_full')
        self.assertEqual(self._create_team(self.c, 'Alpha').status_code, 409)  # name taken

    def test_teammates_share_solves(self):
        code = self._create_team(self.a).data['my_team']['invite_code']
        self.client.force_authenticate(self.b)
        self.client.post(f'{self.base}/register', {'action': 'join', 'invite_code': code}, format='json')
        self.client.post(f'{self.base}/challenges/{self.ch.id}/submit', {'flag': 'AQ{c}'}, format='json')
        self.client.force_authenticate(self.a)
        r = self.client.post(f'{self.base}/challenges/{self.ch.id}/submit', {'flag': 'AQ{c}'}, format='json')
        self.assertEqual(r.data['status'], 'already_solved')
        self.assertTrue(self.client.get(f'{self.base}/challenges').data['challenges'][0]['solved'])

    def test_upcoming_event_blocks_challenges_and_ended_blocks_submit(self):
        self.event.starts_at = timezone.now() + timedelta(days=1)
        self.event.ends_at = timezone.now() + timedelta(days=2)
        self.event.save()
        self._create_team(self.a)
        self.assertEqual(self.client.get(f'{self.base}/challenges').data['code'], 'not_started')
        self.event.starts_at = timezone.now() - timedelta(days=2)
        self.event.ends_at = timezone.now() - timedelta(days=1)
        self.event.save()
        r = self.client.post(f'{self.base}/challenges/{self.ch.id}/submit', {'flag': 'AQ{c}'}, format='json')
        self.assertEqual(r.data['code'], 'not_live')

    def test_dynamic_scoring_and_hint_cost_on_scoreboard(self):
        dyn = make_challenge(self.event, title='Dyn', flag='AQ{d}', points=500, min_points=100, decay=3)
        hint = Hint.objects.create(challenge=dyn, content='secret hint', cost=40)
        self._create_team(self.a, 'Team A')
        self.client.post(f'{self.base}/challenges/{dyn.id}/hints/{hint.id}/unlock')
        locked = self.client.get(f'{self.base}/challenges/{dyn.id}').data['challenge']['hints'][0]
        self.assertEqual(locked['content'], 'secret hint')
        self.client.post(f'{self.base}/challenges/{dyn.id}/submit', {'flag': 'AQ{d}'}, format='json')
        for u, n in ((self.b, 'Team B'), (self.c, 'Team C')):
            self._create_team(u, n)
            self.client.post(f'{self.base}/challenges/{dyn.id}/submit', {'flag': 'AQ{d}'}, format='json')
        rows, _ = build_scoreboard(self.event)
        by = {r['team']: r['score'] for r in rows}
        value = dyn.value_for(3)
        self.assertEqual(by['Team B'], value)
        self.assertEqual(by['Team A'], value - 40)  # hint cost deducted
        self.assertEqual(rows[0]['rank'], 1)

    def test_hint_hidden_until_unlocked(self):
        hint = Hint.objects.create(challenge=self.ch, content='top secret', cost=5)
        self._create_team(self.a)
        d = self.client.get(f'{self.base}/challenges/{self.ch.id}').data['challenge']
        self.assertIsNone(d['hints'][0]['content'])
        self.assertNotIn('top secret', str(d))
        self.assertEqual(hint.id, d['hints'][0]['id'])

    def test_scoreboard_freeze_hides_late_solves_publicly(self):
        now = timezone.now()
        self.event.freeze_at = now - timedelta(minutes=30)
        self.event.save()
        self._create_team(self.a, 'Team A')
        self.client.post(f'{self.base}/challenges/{self.ch.id}/submit', {'flag': 'AQ{c}'}, format='json')
        anon = self.client.__class__()
        r = anon.get(f'{self.base}/scoreboard')
        self.assertTrue(r.data['frozen'])
        self.assertEqual(r.data['rows'], [])  # solve happened after the freeze
        staff = make_user(9, is_staff=True)
        anon.force_authenticate(staff)
        self.assertEqual(len(anon.get(f'{self.base}/scoreboard').data['rows']), 1)

    def test_enrollment_gate(self):
        from cohorts.models import Cohort
        from enrollments.models import Enrollment
        cohort = Cohort.objects.create(
            name='C1', slug='c1', description='d', color='x', image='http://x.com/i.png', duration='1m',
            level='Beginner', start_date='now', price=1, original_price=2)
        self.event.cohort, self.event.require_enrollment = cohort, True
        self.event.save()
        self.client.force_authenticate(self.a)
        r = self.client.post(f'{self.base}/register', {'action': 'solo'}, format='json')
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.data['code'], 'enrollment_required')
        Enrollment.objects.create(user=self.a, cohort=cohort, amount=1, status='active')
        self.assertEqual(self.client.post(f'{self.base}/register', {'action': 'solo'}, format='json').status_code, 201)

    def test_leave_only_before_start_and_staff_stats(self):
        self.event.starts_at = timezone.now() + timedelta(days=1)
        self.event.ends_at = timezone.now() + timedelta(days=2)
        self.event.save()
        self._create_team(self.a, 'Team Z')
        self.assertEqual(self.client.post(f'{self.base}/leave').status_code, 200)
        self.assertFalse(self.event.teams.exists())
        self.assertEqual(self.client.get(f'{self.base}/stats').status_code, 403)
        self.client.force_authenticate(make_user(8, is_staff=True))
        self.assertEqual(self.client.get(f'{self.base}/stats').status_code, 200)

    def test_global_leaderboard(self):
        self._create_team(self.a, 'Team A')
        self.client.post(f'{self.base}/challenges/{self.ch.id}/submit', {'flag': 'AQ{c}'}, format='json')
        r = self.client.get('/api/ctf/leaderboard')
        self.assertEqual(r.data['rows'][0]['score'], 100)
        self.assertNotIn('@', str(r.data))
        self.assertEqual(r.data['me']['solved'], 1)

    def test_public_scoreboard_excludes_opted_out_solo_user(self):
        opted_out = make_user(4, leaderboard_opt_out=True)
        visible_team = self._create_score_team('Visible solo', self.a)
        self._create_score_team('Private solo', opted_out)
        Solve.objects.create(challenge=self.ch, team=visible_team, user=self.a)
        Solve.objects.create(
            challenge=make_challenge(self.event, title='Private solve'),
            team=Team.objects.get(name='Private solo'),
            user=opted_out,
        )

        response = self.client.get(f'{self.base}/scoreboard')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data['rows']), 1)
        self.assertEqual(response.data['rows'][0]['team'], 'Visible solo')
        self.assertEqual(response.data['rows'][0]['score'], 100)
        self.assertNotIn('P4', str(response.data))
        self.assertNotIn('Private solo', str(response.data))

    def test_public_scoreboard_anonymizes_mixed_team_and_excludes_private_solves(self):
        opted_out = make_user(4, leaderboard_opt_out=True)
        team = self._create_score_team('Secret P4 identity', self.a, opted_out)
        private_challenge = make_challenge(self.event, title='Private solve')
        Solve.objects.create(challenge=self.ch, team=team, user=self.a)
        Solve.objects.create(challenge=private_challenge, team=team, user=opted_out)

        response = self.client.get(f'{self.base}/scoreboard')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data['rows']), 1)
        row = response.data['rows'][0]
        self.assertEqual(row['team'], f'Team {team.id}')
        self.assertEqual(row['score'], 100)
        self.assertEqual(row['solves'], 1)
        self.assertNotIn('Secret P4 identity', str(response.data))
        self.assertNotIn('P4', str(response.data))
        self.assertNotIn('members', row)

    def test_public_scoreboard_preserves_opted_in_team_score_and_name(self):
        team = self._create_score_team('Public team', self.a, self.b)
        second_challenge = make_challenge(self.event, title='Second solve')
        Solve.objects.create(challenge=self.ch, team=team, user=self.a)
        Solve.objects.create(challenge=second_challenge, team=team, user=self.b)

        response = self.client.get(f'{self.base}/scoreboard')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data['rows']), 1)
        self.assertEqual(response.data['rows'][0]['team'], 'Public team')
        self.assertEqual(response.data['rows'][0]['score'], 200)
        self.assertEqual(response.data['rows'][0]['solves'], 2)


class SeedCommandTests(APITestCase):
    def test_seed_is_idempotent_and_flags_are_hashed(self):
        from django.core.management import call_command
        call_command('seed_ctf', '--demo', verbosity=0)
        n = Challenge.objects.count()
        self.assertGreater(n, 0)
        call_command('seed_ctf', '--demo', verbosity=0)
        self.assertEqual(Challenge.objects.count(), n)
        self.assertTrue(CTFEvent.objects.filter(slug='practice', kind='practice').exists())
        ch = Challenge.objects.get(event__slug='practice', title='Warm-up: Base64')
        self.assertTrue(ch.check_flag('AQ{base64_is_not_encryption}'))
        self.assertEqual(ch.hints.count(), 1)
