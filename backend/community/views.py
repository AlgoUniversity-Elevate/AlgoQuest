# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from cohorts.models import Cohort
from enrollments.models import Enrollment
from .models import CommunityReply, CommunityThread


def _cohort_for_member(request, cohort_slug):
    cohort = get_object_or_404(Cohort, slug=cohort_slug, is_active=True)
    if not request.user.is_staff and not Enrollment.objects.filter(
        user=request.user, cohort=cohort, status__in=['active', 'completed']
    ).exists():
        return cohort, Response({'error': 'You must be enrolled in this cohort to access community.'}, status=403)
    return cohort, None


def _user_name(user):
    return user.get_full_name() or user.email


def _serialize_reply(reply):
    return {
        'id': reply.id,
        'body': reply.body,
        'author': {'id': reply.author_id, 'name': _user_name(reply.author)},
        'createdAt': reply.created_at,
    }


def _serialize_thread(thread):
    return {
        'id': thread.id,
        'title': thread.title,
        'body': thread.body,
        'kind': thread.kind,
        'isPinned': thread.is_pinned,
        'acceptedReplyId': thread.accepted_reply_id,
        'author': {'id': thread.author_id, 'name': _user_name(thread.author)},
        'createdAt': thread.created_at,
        'replies': [_serialize_reply(reply) for reply in thread.replies.all()],
    }


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def threads(request, cohort_slug):
    cohort, error = _cohort_for_member(request, cohort_slug)
    if error:
        return error
    if request.method == 'GET':
        qs = (
            CommunityThread.objects.filter(cohort=cohort)
            .select_related('author', 'accepted_reply')
            .prefetch_related('replies__author')
        )
        return Response({'threads': [_serialize_thread(t) for t in qs]})

    title = (request.data.get('title') or '').strip()
    body = (request.data.get('body') or '').strip()
    kind = request.data.get('kind', 'discussion')
    if not title or not body:
        return Response({'error': 'Title and body are required.'}, status=400)
    if kind not in ('discussion', 'question', 'announcement'):
        return Response({'error': 'Invalid thread kind.'}, status=400)
    if kind == 'announcement' and not request.user.is_staff:
        return Response({'error': 'Only instructors can create announcements.'}, status=403)
    thread = CommunityThread.objects.create(cohort=cohort, author=request.user, title=title, body=body, kind=kind)
    return Response({'thread': _serialize_thread(thread)}, status=201)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def replies(request, cohort_slug, thread_id):
    cohort, error = _cohort_for_member(request, cohort_slug)
    if error:
        return error
    thread = get_object_or_404(CommunityThread, id=thread_id, cohort=cohort)
    body = (request.data.get('body') or '').strip()
    if not body:
        return Response({'error': 'Reply body is required.'}, status=400)
    reply = CommunityReply.objects.create(thread=thread, author=request.user, body=body)
    return Response({'reply': _serialize_reply(reply)}, status=201)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def pin_thread(request, cohort_slug, thread_id):
    cohort, error = _cohort_for_member(request, cohort_slug)
    if error:
        return error
    if not request.user.is_staff:
        return Response({'error': 'Only instructors can pin announcements.'}, status=403)
    thread = get_object_or_404(CommunityThread, id=thread_id, cohort=cohort)
    if thread.kind != 'announcement':
        return Response({'error': 'Only announcements can be pinned.'}, status=400)
    thread.is_pinned = not thread.is_pinned
    thread.save(update_fields=['is_pinned'])
    return Response({'thread': _serialize_thread(thread)})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def accept_reply(request, cohort_slug, thread_id):
    cohort, error = _cohort_for_member(request, cohort_slug)
    if error:
        return error
    thread = get_object_or_404(CommunityThread, id=thread_id, cohort=cohort)
    if request.user != thread.author and not request.user.is_staff:
        return Response({'error': 'Only the thread author or an instructor can accept an answer.'}, status=403)
    reply_id = request.data.get('replyId')
    if reply_id is None:
        thread.accepted_reply = None
    else:
        reply = get_object_or_404(CommunityReply, id=reply_id, thread=thread)
        thread.accepted_reply = reply
    thread.save(update_fields=['accepted_reply'])
    return Response({'thread': _serialize_thread(thread)})
