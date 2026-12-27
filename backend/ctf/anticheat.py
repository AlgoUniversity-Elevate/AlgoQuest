# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Flags suspicious submissions for organizers. It never blocks or penalises."""
from .models import CheatAlert, Submission, Team


def _alert(kind, challenge, team, other_id):
    CheatAlert.objects.get_or_create(kind=kind, challenge=challenge, team=team, other_team_id=other_id)


def inspect_submission(challenge, team, flag, correct, ip):
    value = flag.strip()
    if challenge.per_team_flags:
        if not correct and value.startswith('AQ{'):
            others = Team.objects.filter(event_id=challenge.event_id).exclude(pk=team.pk)
            for other_id in others.values_list('pk', flat=True):
                if value == challenge.team_flag(other_id):
                    _alert(CheatAlert.FOREIGN_FLAG, challenge, team, other_id)
                    break
    elif correct and ip:
        # A weak signal (campuses share addresses), so only on a correct flag.
        others = Submission.objects.filter(challenge=challenge, is_correct=True, ip_address=ip).exclude(team=team)
        for other_id in set(others.values_list('team_id', flat=True)):
            _alert(CheatAlert.SHARED_IP, challenge, team, other_id)
