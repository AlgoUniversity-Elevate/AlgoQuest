# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import hashlib
import re
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import Count, F, Max, Q, Sum
from django.http import FileResponse
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response

from analytics import events as analytics_events, track

from .anticheat import inspect_submission
from .models import CTFEvent, Challenge, ChallengeFile, Hint, HintUnlock, Solve, Submission, Team, TeamMember
from .scoring import build_scoreboard, challenge_stats, freeze_cutoff
from .serializers import ChallengeListSerializer, EventDetailSerializer, EventSerializer, display_name


def _strip_flag(description):
    """Remove any AQ{...} flag values and 'Flag: ...' lines from challenge descriptions."""
    if not description:
        return description
    text = re.sub(r'AQ\{[^}]*\}', '[HIDDEN]', description)
    text = re.sub(r'\n*\**Flag\**:\s*`?\[HIDDEN\]`?\s*\n*', '\n', text)
    text = re.sub(r'\n*\**Flag\**:\s*`?\[HIDDEN\]`?\s*', '\n', text)
    return text.strip()

MAX_FLAG_LENGTH = 256
SUBMISSIONS_PER_MINUTE = 20          # per user, across all challenges
WRONG_PER_MINUTE_PER_CHALLENGE = 8   # per user, per challenge


# --------------------------------------------------------------------------- helpers
def _err(message, status=400, code=None):
    payload = {'error': message}
    if code:
        payload['code'] = code
    return Response(payload, status=status)


def _is_staff(user):
    return bool(user and user.is_authenticated and user.is_staff)


def _get_event(request, slug):
    qs = CTFEvent.objects.all()
    if not _is_staff(request.user):
        qs = qs.filter(is_published=True)
    try:
        return qs.get(slug=slug)
    except CTFEvent.DoesNotExist:
        raise NotFound('Event not found.')


def _membership(user, event):
    return TeamMember.objects.select_related('team').filter(event=event, user=user).first()


def _enrollment_ok(user, event):
    if not (event.require_enrollment and event.cohort_slug):
        return True
    # Enrollments live in AlgoQuest; they arrive as a claim on the service token.
    return event.cohort_slug in getattr(user, 'cohort_slugs', ())


def _create_team(event, user, name, solo=False):
    team = Team.objects.create(event=event, name=name, captain=user, is_solo=solo)
    TeamMember.objects.create(team=team, event=event, user=user)
    return team


def _ensure_membership(user, event):
    """Practice arena: lazily create a solo team on first use."""
    member = _membership(user, event)
    if member or not event.is_practice:
        return member
    base = display_name(user)[:50]
    for name in (base, f'{base}-{user.id}'):
        try:
            with transaction.atomic():
                _create_team(event, user, name, solo=True)
            break
        except IntegrityError:
            member = _membership(user, event)  # lost a race with ourselves/another tab
            if member:
                return member
    return _membership(user, event)


def _team_payload(team, include_code=True):
    members = [{'name': display_name(m.user), 'is_captain': m.user_id == team.captain_id}
               for m in team.members.select_related('user')]
    data = {'id': team.id, 'name': team.name, 'is_solo': team.is_solo, 'members': members}
    if include_code and not team.is_solo:
        data['invite_code'] = team.invite_code
    return data


def _challenge_access(request, event):
    """Return (member, error_response). Enforces login, enrollment, registration and phase."""
    user = request.user
    staff = _is_staff(user)
    if not staff and not _enrollment_ok(user, event):
        return None, _err('This event is only open to enrolled students.', 403, 'enrollment_required')
    member = _ensure_membership(user, event)
    if not staff:
        if event.phase() == CTFEvent.PHASE_UPCOMING:
            return None, _err('This event has not started yet.', 403, 'not_started')
        if member is None:
            return None, _err('Register for the event to access challenges.', 403, 'not_registered')
    return member, None


def _visible_challenges(event, staff=False):
    qs = Challenge.objects.filter(event=event)
    if not staff:
        qs = qs.filter(is_published=True).filter(Q(release_at__isnull=True) | Q(release_at__lte=timezone.now()))
    return qs


def _client_ip(request):
    return request.META.get('HTTP_X_REAL_IP') or request.META.get('REMOTE_ADDR')


# --------------------------------------------------------------------------- events
@api_view(['GET'])
@permission_classes([AllowAny])
def event_list(request):
    qs = CTFEvent.objects.all()
    if not _is_staff(request.user):
        qs = qs.filter(is_published=True)
    qs = qs.annotate(
        challenge_count=Count('challenges', filter=Q(challenges__is_published=True), distinct=True),
        participant_count=Count('participants', distinct=True),
    )
    events = sorted(qs, key=lambda e: (not e.is_practice, e.starts_at is None, e.starts_at))
    data = EventSerializer(events, many=True).data
    # Show live/upcoming first, ended last (practice stays on top).
    order = {'live': 0, 'upcoming': 1, 'ended': 2}
    data = sorted(data, key=lambda e: (e['kind'] != 'practice', order[e['phase']]))
    return Response({'events': data})


@api_view(['GET'])
@permission_classes([AllowAny])
def event_detail(request, slug):
    event = _get_event(request, slug)
    event.challenge_count = event.challenges.filter(is_published=True).count()
    event.participant_count = event.participants.count()
    payload = {'event': EventDetailSerializer(event).data, 'my_team': None, 'can_play': None}
    if request.user.is_authenticated:
        member = _membership(request.user, event)
        payload['my_team'] = _team_payload(member.team) if member else None
        payload['can_play'] = _enrollment_ok(request.user, event)
    return Response(payload)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def register(request, slug):
    """Create a team, join with an invite code, or play solo."""
    event = _get_event(request, slug)
    user = request.user
    if event.phase() == CTFEvent.PHASE_ENDED:
        return _err('This event has ended.', 400, 'ended')
    if not event.registration_open and not event.is_practice:
        return _err('Registration is closed.', 400, 'registration_closed')
    if not _enrollment_ok(user, event):
        return _err('This event is only open to enrolled students.', 403, 'enrollment_required')
    if _membership(user, event):
        return _err('You are already registered for this event.', 400, 'already_registered')

    action = request.data.get('action', 'solo')
    try:
        with transaction.atomic():
            if action == 'solo':
                team = _create_team(event, user, f'{display_name(user)[:50]}-{user.id}', solo=True)
            elif action == 'create':
                if event.team_mode == CTFEvent.MODE_SOLO:
                    return _err('This event is solo only.', 400)
                name = str(request.data.get('name', '')).strip()
                if not (3 <= len(name) <= 60):
                    return _err('Team name must be 3-60 characters.', 400)
                team = _create_team(event, user, name)
            elif action == 'join':
                if event.team_mode == CTFEvent.MODE_SOLO:
                    return _err('This event is solo only.', 400)
                code = str(request.data.get('invite_code', '')).strip()
                team = Team.objects.select_for_update().filter(event=event, invite_code=code, is_solo=False).first()
                if not team:
                    return _err('Invalid invite code.', 404, 'invalid_invite')
                if team.members.count() >= event.max_team_size:
                    return _err('That team is full.', 400, 'team_full')
                TeamMember.objects.create(team=team, event=event, user=user)
                track(analytics_events.CTF_TEAM_JOINED, user=user, request=request, properties={'event': event.slug})
            else:
                return _err('Unknown action.', 400)
    except IntegrityError:
        return _err('A team with that name already exists.', 409, 'name_taken')

    track(analytics_events.CTF_REGISTERED, user=user, request=request, properties={'event': event.slug, 'action': action})
    return Response({'my_team': _team_payload(team)}, status=201)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def leave(request, slug):
    event = _get_event(request, slug)
    if event.is_practice or event.phase() != CTFEvent.PHASE_UPCOMING:
        return _err('You can only leave before the event starts.', 400)
    member = _membership(request.user, event)
    if not member:
        return _err('You are not registered.', 404)
    team = member.team
    with transaction.atomic():
        member.delete()
        remaining = team.members.order_by('joined_at').first()
        if remaining is None:
            team.delete()
        elif team.captain_id == request.user.id:
            team.captain = remaining.user
            team.save(update_fields=['captain'])
    return Response({'left': True})


# --------------------------------------------------------------------------- challenges
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def challenge_list(request, slug):
    event = _get_event(request, slug)
    member, error = _challenge_access(request, event)
    if error:
        return error
    qs = _visible_challenges(event, _is_staff(request.user)).annotate(
        hint_count=Count('hints', distinct=True), file_count=Count('files', distinct=True),
    )
    solved_ids = set(Solve.objects.filter(team=member.team).values_list('challenge_id', flat=True)) if member else set()
    ctx = {'stats': challenge_stats(event, until=freeze_cutoff(event, request.user)), 'solved_ids': solved_ids}
    return Response({
        'challenges': ChallengeListSerializer(qs, many=True, context=ctx).data,
        'phase': event.phase(),
        'my_team': _team_payload(member.team) if member else None,
    })


def _get_challenge(request, event, challenge_id):
    try:
        return _visible_challenges(event, _is_staff(request.user)).get(pk=challenge_id)
    except Challenge.DoesNotExist:
        raise NotFound('Challenge not found.')


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def challenge_detail(request, slug, challenge_id):
    event = _get_event(request, slug)
    member, error = _challenge_access(request, event)
    if error:
        return error
    ch = _get_challenge(request, event, challenge_id)
    cutoff = freeze_cutoff(event, request.user)
    stats = challenge_stats(event, until=cutoff)
    points, solve_count = stats.get(ch.id, (ch.points, 0))

    unlocked = {}
    attempts = 0
    solved = False
    if member:
        unlocked = {u.hint_id: u for u in HintUnlock.objects.filter(team=member.team, hint__challenge=ch)}
        attempts = Submission.objects.filter(team=member.team, challenge=ch).count()
        solved = Solve.objects.filter(team=member.team, challenge=ch).exists()

    hints = [{
        'id': h.id, 'cost': h.cost, 'unlocked': h.id in unlocked,
        'content': h.content if h.id in unlocked else None,
    } for h in ch.hints.all()]
    recent = ch.solves.select_related('team').order_by('solved_at')
    if cutoff:
        recent = recent.filter(solved_at__lte=cutoff)
    solvers = [{
        'team': s.team.name, 'solved_at': s.solved_at, 'first_blood': s.is_first_blood,
    } for s in recent[:10]]

    return Response({'challenge': {
        'id': ch.id, 'title': ch.title, 'category': ch.category, 'difficulty': ch.difficulty,
        'description': _strip_flag(ch.description), 'author': ch.author_name, 'tags': ch.tag_list,
        'connection_info': ch.connection_info, 'points': points, 'solves': solve_count,
        'solved': solved, 'attempts': attempts, 'max_attempts': ch.max_attempts,
        'files': [{'id': f.id, 'name': f.name, 'size': f.file.size if f.file and f.file.storage.exists(f.file.name) else None}
                  for f in ch.files.all()],
        'hints': hints, 'recent_solvers': solvers, 'has_instance': bool(ch.image),
    }})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def submit_flag(request, slug, challenge_id):
    event = _get_event(request, slug)
    member, error = _challenge_access(request, event)
    if error:
        return error
    if member is None:
        return _err('Register for the event first.', 403, 'not_registered')
    if event.phase() != CTFEvent.PHASE_LIVE:
        return _err('This event is not accepting submissions.', 400, 'not_live')
    ch = _get_challenge(request, event, challenge_id)

    flag = request.data.get('flag')
    if not isinstance(flag, str) or not flag.strip():
        return _err('Enter a flag.', 400)
    if len(flag) > MAX_FLAG_LENGTH:
        return _err('Flag is too long.', 400)

    team, user = member.team, request.user
    digest = hashlib.sha256(flag.strip().encode()).hexdigest()

    with transaction.atomic():
        # Row locks make "count, check, record" atomic across workers: the team
        # for max_attempts, the user for rate limits. Always team before user.
        Team.objects.select_for_update().get(pk=team.pk)
        type(user).objects.select_for_update().get(pk=user.pk)

        if Solve.objects.filter(challenge=ch, team=team).exists():
            return Response({'status': 'already_solved', 'message': 'Your team already solved this challenge.'})

        window = timezone.now() - timedelta(minutes=1)
        recent = Submission.objects.filter(user=user, created_at__gte=window)
        if recent.count() >= SUBMISSIONS_PER_MINUTE or recent.filter(challenge=ch, is_correct=False).count() >= WRONG_PER_MINUTE_PER_CHALLENGE:
            return _err('Too many attempts. Slow down and try again in a minute.', 429, 'rate_limited')

        if ch.max_attempts and Submission.objects.filter(team=team, challenge=ch).count() >= ch.max_attempts:
            return _err('Your team has used all attempts for this challenge.', 403, 'no_attempts_left')

        correct = ch.check_flag(flag, team)
        ip = _client_ip(request)
        Submission.objects.create(
            challenge=ch, team=team, user=user, is_correct=correct, ip_address=ip, flag_digest=digest,
        )
        inspect_submission(ch, team, flag, correct, ip)

        if correct:
            # Serialises solvers of this challenge, so only one can be first.
            Challenge.objects.select_for_update().get(pk=ch.pk)
            first = not Solve.objects.filter(challenge=ch).exists()
            Solve.objects.create(challenge=ch, team=team, user=user, is_first_blood=first)

    track(analytics_events.CTF_FLAG_SUBMITTED, user=user, request=request,
          properties={'event': event.slug, 'challenge_id': ch.id, 'correct': correct})
    if not correct:
        return Response({'status': 'incorrect', 'message': 'Incorrect flag. Keep trying!'})

    points, _ = challenge_stats(event, until=freeze_cutoff(event, user)).get(ch.id, (ch.points, 0))
    track(analytics_events.CTF_CHALLENGE_SOLVED, user=user, request=request,
          properties={'event': event.slug, 'challenge_id': ch.id, 'first_blood': first, 'points': points})
    return Response({'status': 'correct', 'message': 'Correct! 🎉', 'points': points, 'first_blood': first})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def unlock_hint(request, slug, challenge_id, hint_id):
    event = _get_event(request, slug)
    member, error = _challenge_access(request, event)
    if error:
        return error
    if member is None:
        return _err('Register for the event first.', 403, 'not_registered')
    if event.phase() != CTFEvent.PHASE_LIVE:
        return _err('This event is not live.', 400, 'not_live')
    ch = _get_challenge(request, event, challenge_id)
    try:
        hint = ch.hints.get(pk=hint_id)
    except Hint.DoesNotExist:
        raise NotFound('Hint not found.')

    unlock, created = HintUnlock.objects.get_or_create(
        hint=hint, team=member.team, defaults={'user': request.user, 'cost': hint.cost},
    )
    if created:
        track(analytics_events.CTF_HINT_UNLOCKED, user=request.user, request=request,
              properties={'event': event.slug, 'challenge_id': ch.id, 'cost': hint.cost})
    return Response({'hint': {'id': hint.id, 'cost': hint.cost, 'unlocked': True, 'content': hint.content}})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def download_file(request, slug, challenge_id, file_id):
    event = _get_event(request, slug)
    _member, error = _challenge_access(request, event)
    if error:
        return error
    ch = _get_challenge(request, event, challenge_id)
    try:
        f = ChallengeFile.objects.get(pk=file_id, challenge=ch)
        return FileResponse(f.file.open('rb'), as_attachment=True, filename=f.name)
    except (ChallengeFile.DoesNotExist, FileNotFoundError, ValueError):
        raise NotFound('File not found.')


# --------------------------------------------------------------------------- scoreboard
def _scoreboard_etag(request, event, until):
    """Changes whenever the board could: a few cheap aggregates, no scoring."""
    solves = Solve.objects.filter(challenge__event=event)
    unlocks = HintUnlock.objects.filter(hint__challenge__event=event)
    if until:
        solves, unlocks = solves.filter(solved_at__lte=until), unlocks.filter(unlocked_at__lte=until)
    state = (
        request.user.pk, request.user.is_staff, event.updated_at, until,
        solves.aggregate(Count('id'), Max('id')), unlocks.aggregate(Count('id'), Max('id')),
        Challenge.objects.filter(event=event).aggregate(Max('updated_at')),
        event.teams.count(), _membership(request.user, event) is not None if request.user.is_authenticated else None,
    )
    return f'"{hashlib.sha256(repr(state).encode()).hexdigest()[:32]}"'


@api_view(['GET'])
@permission_classes([AllowAny])
def scoreboard(request, slug):
    event = _get_event(request, slug)
    if event.phase() == CTFEvent.PHASE_UPCOMING and not _is_staff(request.user):
        return Response({'rows': [], 'timeline': {}, 'frozen': False, 'my_team_id': None})

    frozen = event.is_frozen()
    until = freeze_cutoff(event, request.user)
    etag = _scoreboard_etag(request, event, until)
    if request.headers.get('If-None-Match') == etag:
        return Response(status=304, headers={'ETag': etag, 'Cache-Control': 'private, no-cache'})
    rows, timeline = build_scoreboard(event, until=until)

    my_team_id = None
    if request.user.is_authenticated:
        member = _membership(request.user, event)
        my_team_id = member.team_id if member else None

    top = rows[:100]
    mine = next((r for r in rows if r['team_id'] == my_team_id), None) if my_team_id else None
    return Response({
        'rows': top, 'my_row': mine, 'timeline': {str(k): v for k, v in timeline.items()},
        'frozen': frozen, 'my_team_id': my_team_id, 'total_teams': len(rows),
    }, headers={'ETag': etag, 'Cache-Control': 'private, no-cache'})


@api_view(['GET'])
@permission_classes([AllowAny])
def global_leaderboard(request):
    """All-time rating: sum of base challenge points across a user's team solves."""
    now = timezone.now()
    # Solves made during a freeze stay hidden until that event ends.
    hidden = Q(challenge__event__freeze_at__lte=now, solved_at__gt=F('challenge__event__freeze_at')) & (
        Q(challenge__event__ends_at__isnull=True) | Q(challenge__event__ends_at__gt=now))
    public = Solve.objects.filter(challenge__event__is_published=True)
    if not _is_staff(request.user):
        public = public.exclude(hidden)
    rows = (
        public
        .values('user_id', 'user__first_name')
        .annotate(score=Sum('challenge__points'), solved=Count('id'))
        .order_by('-score', 'user_id')[:50]
    )
    data = [{
        'rank': i, 'name': (r['user__first_name'] or 'player'),
        'score': r['score'], 'solved': r['solved'], 'user_id': r['user_id'],
    } for i, r in enumerate(rows, 1)]
    me = None
    if request.user.is_authenticated:
        agg = Solve.objects.filter(user=request.user, challenge__event__is_published=True).aggregate(
            score=Sum('challenge__points'), solved=Count('id'))
        by_cat = dict(Solve.objects.filter(user=request.user, challenge__event__is_published=True)
                      .values_list('challenge__category').annotate(n=Count('id')))
        me = {'score': agg['score'] or 0, 'solved': agg['solved'] or 0, 'by_category': by_cat}
    for r in data:
        r.pop('user_id')
    return Response({'rows': data, 'me': me})


# --------------------------------------------------------------------------- organizer
@api_view(['GET'])
@permission_classes([IsAdminUser])
def event_stats(request, slug):
    event = _get_event(request, slug)
    stats = challenge_stats(event)
    subs = Submission.objects.filter(challenge__event=event)
    per = {r['challenge_id']: r for r in subs.values('challenge_id').annotate(
        total=Count('id'), correct=Count('id', filter=Q(is_correct=True)))}
    return Response({
        'teams': event.teams.count(), 'participants': event.participants.count(),
        'submissions': subs.count(), 'correct_submissions': subs.filter(is_correct=True).count(),
        'challenges': [{
            'id': c.id, 'title': c.title, 'published': c.is_published,
            'points': stats.get(c.id, (c.points, 0))[0], 'solves': stats.get(c.id, (0, 0))[1],
            'attempts': per.get(c.id, {}).get('total', 0),
        } for c in event.challenges.all()],
    })
