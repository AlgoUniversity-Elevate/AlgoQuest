# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0

from collections import defaultdict

from django.db.models import Sum

from .models import Challenge, HintUnlock, Solve


def challenge_stats(event, until=None):
    """Return {challenge_id: (current_points, solve_count)} for the event."""
    solves = Solve.objects.filter(challenge__event=event)
    if until is not None:
        solves = solves.filter(solved_at__lte=until)
    counts = defaultdict(int)
    for cid in solves.values_list('challenge_id', flat=True):
        counts[cid] += 1
    return {c.id: (c.value_for(counts[c.id]), counts[c.id]) for c in Challenge.objects.filter(event=event)}


def build_scoreboard(event, until=None, timeline_top=10):
    """Return (rows, timeline).

    rows:     [{rank, team_id, team, score, solves, last_solve_at}]
    timeline: {team_id: [{t, score}]} cumulative score points for top teams.
    """
    stats = challenge_stats(event, until=until)
    opted_out_team_ids = set(
        event.participants.filter(user__leaderboard_opt_out=True).values_list('team_id', flat=True)
    )
    solves = (
        Solve.objects.filter(
            challenge__event=event,
            user__leaderboard_opt_out=False,
        )
        .select_related('team')
        .order_by('solved_at')
    )
    if until is not None:
        solves = solves.filter(solved_at__lte=until)

    hint_qs = HintUnlock.objects.filter(
        hint__challenge__event=event,
        user__leaderboard_opt_out=False,
    )
    if until is not None:
        hint_qs = hint_qs.filter(unlocked_at__lte=until)
    hint_costs = {r['team_id']: r['total'] for r in hint_qs.values('team_id').annotate(total=Sum('cost'))}

    teams = {}
    events = defaultdict(list)
    for s in solves:
        row = teams.setdefault(s.team_id, {
            'team_id': s.team_id,
            'team': (
                f'Team {s.team_id}'
                if s.team_id in opted_out_team_ids
                else s.team.name
            ),
            'score': 0,
            'solves': 0,
            'last_solve_at': None,
        })
        pts = stats.get(s.challenge_id, (0, 0))[0]
        row['score'] += pts
        row['solves'] += 1
        row['last_solve_at'] = s.solved_at
        events[s.team_id].append(s)

    for tid, row in teams.items():
        row['score'] = max(row['score'] - hint_costs.get(tid, 0), 0)

    rows = sorted(teams.values(), key=lambda r: (-r['score'], r['last_solve_at']))
    for i, r in enumerate(rows, 1):
        r['rank'] = i

    timeline = {}
    for r in rows[:timeline_top]:
        running, points = 0, []
        for s in events[r['team_id']]:
            running += stats.get(s.challenge_id, (0, 0))[0]
            points.append({'t': s.solved_at.isoformat(), 'score': running})
        timeline[r['team_id']] = points
    return rows, timeline
