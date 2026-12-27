# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Per-team challenge instances.

This service only records what should be running. The instancer agent
(``instancer/agent.py``) runs on a separate host, polls :func:`work`, drives
Docker there and reports back. So neither this API nor its database ever needs
a Docker socket, and the lab host holds nothing but its worker token.
"""
import hmac
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response

from .models import CTFEvent, Instance, Team
from .views import _challenge_access, _err, _get_challenge, _get_event


def _payload(instance):
    if instance is None:
        return {'instance': None}
    connection = ''
    if instance.status == Instance.RUNNING:
        template = instance.challenge.connection_template or '{host}:{port}'
        connection = template.replace('{host}', instance.host).replace('{port}', str(instance.port))
    return {'instance': {'status': instance.status, 'connection': connection, 'expires_at': instance.expires_at}}


def _expire(queryset):
    queryset.filter(status__in=Instance.ACTIVE, expires_at__lte=timezone.now()).update(status=Instance.STOPPING)


@api_view(['GET', 'POST', 'DELETE'])
@permission_classes([IsAuthenticated])
def team_instance(request, slug, challenge_id):
    event = _get_event(request, slug)
    member, error = _challenge_access(request, event)
    if error:
        return error
    if member is None:
        return _err('Register for the event first.', 403, 'not_registered')
    challenge = _get_challenge(request, event, challenge_id)
    if not challenge.image:
        return _err('This challenge has no instances.', 404)
    mine = Instance.objects.filter(challenge=challenge, team=member.team)
    _expire(mine)

    if request.method == 'DELETE':
        mine.filter(status__in=Instance.ACTIVE).update(status=Instance.STOPPING)
    elif request.method == 'POST':
        if event.phase() != CTFEvent.PHASE_LIVE:
            return _err('This event is not live.', 400, 'not_live')
        try:
            with transaction.atomic():
                Team.objects.select_for_update().get(pk=member.team_id)
                if not mine.filter(status__in=Instance.ACTIVE).exists():
                    active = Instance.objects.filter(status__in=Instance.ACTIVE, expires_at__gt=timezone.now())
                    if active.filter(team=member.team).count() >= settings.INSTANCES_PER_TEAM:
                        return _err('Stop another instance first.', 409, 'instance_limit')
                    if active.count() >= settings.INSTANCES_TOTAL:
                        return _err('All instance slots are busy. Try again shortly.', 503, 'instances_full')
                    Instance.objects.create(
                        challenge=challenge, team=member.team,
                        expires_at=timezone.now() + timedelta(minutes=settings.INSTANCE_TTL_MINUTES))
        except IntegrityError:
            pass  # a teammate started it at the same moment
    return Response(_payload(mine.select_related('challenge').first()))


class IsInstancer(BasePermission):
    def has_permission(self, request, view):
        expected = settings.INSTANCER_TOKEN
        given = request.headers.get('Authorization', '')
        return bool(expected) and hmac.compare_digest(given.encode(), f'Worker {expected}'.encode())


@api_view(['GET'])
@authentication_classes([])
@permission_classes([IsInstancer])
def work(request):
    """Everything that should be running right now; the agent removes the rest."""
    _expire(Instance.objects.all())
    # Nothing is left to stop on a failed or stopped row, and a stop request is
    # complete once the instance is no longer listed.
    Instance.objects.filter(status=Instance.STOPPING).update(status=Instance.STOPPED)
    run = []
    for i in Instance.objects.filter(status__in=Instance.ACTIVE).select_related('challenge__event'):
        if i.challenge.event.phase() != CTFEvent.PHASE_LIVE:
            i.status = Instance.STOPPED
            i.save(update_fields=['status'])
            continue
        flag = i.challenge.team_flag(i.team_id) if i.challenge.per_team_flags else None
        run.append({'id': i.id, 'image': i.challenge.image, 'port': i.challenge.internal_port,
                    'flag': flag, 'status': i.status})
    return Response({'run': run})


@api_view(['POST'])
@authentication_classes([])
@permission_classes([IsInstancer])
def report(request, instance_id):
    status = request.data.get('status')
    fields = {}
    if status == Instance.RUNNING:
        host, port = str(request.data.get('host', ''))[:200], request.data.get('port')
        if not host or not isinstance(port, int) or not 0 < port < 65536:
            return _err('host and port are required.')
        fields = {'status': status, 'host': host, 'port': port}
    elif status == Instance.FAILED:
        fields = {'status': status}
    else:
        return _err('Unknown status.')
    updated = Instance.objects.filter(pk=instance_id, status__in=Instance.ACTIVE).update(**fields)
    return Response({'updated': bool(updated)})
