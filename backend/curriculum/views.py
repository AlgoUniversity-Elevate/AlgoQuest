import json
import logging

from django.db.models import Q
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response

from cohorts.models import Cohort
from enrollments.models import Enrollment
from batches.models import BatchEnrollment
from progress.models import DailyActivity
from .models import Module, Lesson, ContentEvent, Video, VideoNote, LessonPost, LessonReply
from .serializers import ModuleSerializer, ModuleAdminSerializer, LessonSerializer, VideoNoteSerializer, LessonPostSerializer, LessonReplySerializer

logger = logging.getLogger(__name__)

def _is_enrolled(user, cohort):
    if not user.is_authenticated:
        return False
    return Enrollment.objects.filter(user=user, cohort=cohort, status='active').exists()


def _user_batch(user, cohort):
    """Returns the Batch the user is assigned to for this cohort, or None."""
    if not user.is_authenticated:
        return None
    enrollment = BatchEnrollment.objects.filter(
        user=user, batch__cohort=cohort
    ).select_related('batch').first()
    return enrollment.batch if enrollment else None


def _module_queryset(cohort, batch=None):
    """
    Returns published modules visible to a student:
    - cohort-wide modules (no batches assigned) always included
    - batch-specific modules included only if the student is in one of those batches
    """
    q = Q(cohort=cohort, is_published=True, batches__isnull=True)
    if batch is not None:
        q |= Q(cohort=cohort, is_published=True, batches=batch)
    return Module.objects.filter(q).distinct().prefetch_related(
        'batches',
        'lessons',
        'lessons__video',
        'lessons__notes',
        'lessons__mcqs',
    )


@api_view(['GET'])
@permission_classes([AllowAny])
def curriculum_detail(request, cohort_slug):
    try:
        cohort = Cohort.objects.get(slug=cohort_slug, is_active=True)
    except Cohort.DoesNotExist:
        return Response({'error': 'Cohort not found'}, status=status.HTTP_404_NOT_FOUND)

    enrolled = _is_enrolled(request.user, cohort)
    batch = _user_batch(request.user, cohort)
    modules = _module_queryset(cohort, batch)

    serializer = ModuleSerializer(
        modules, many=True,
        context={'is_enrolled': enrolled, 'request': request}
    )

    return Response({
        'cohort': {'id': cohort.id, 'name': cohort.name, 'slug': cohort.slug},
        'isEnrolled': enrolled,
        'modules': serializer.data,
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def lesson_detail(request, cohort_slug, lesson_id):
    try:
        cohort = Cohort.objects.get(slug=cohort_slug, is_active=True)
    except Cohort.DoesNotExist:
        return Response({'error': 'Cohort not found'}, status=status.HTTP_404_NOT_FOUND)

    try:
        lesson = Lesson.objects.select_related('module',
            'module__cohort',
            'video'
    ).prefetch_related(
        'notes',
        'mcqs',
        'module__batches'
    ).get(
        id=lesson_id,
        module__cohort=cohort,
        is_published=True,
    )

    except Lesson.DoesNotExist:
        return Response({'error': 'Lesson not found'}, status=status.HTTP_404_NOT_FOUND)

    enrolled = _is_enrolled(request.user, cohort)

    # Batch-specific lesson — user must be in at least one of the assigned batches
    module_batches = list(lesson.module.batches.all())
    if module_batches:
        user_batch = _user_batch(request.user, cohort)
        if user_batch not in module_batches:
            return Response({'error': 'Enrollment required'}, status=status.HTTP_403_FORBIDDEN)
    elif not enrolled and not lesson.is_free_preview:
        return Response({'error': 'Enrollment required'}, status=status.HTTP_403_FORBIDDEN)

    return Response({'lesson': LessonSerializer(lesson, context={'request': request}).data})


@api_view(['GET'])
@permission_classes([AllowAny])
def calendar_events(request, cohort_slug):
    try:
        cohort = Cohort.objects.get(slug=cohort_slug, is_active=True)
    except Cohort.DoesNotExist:
        return Response({'error': 'Cohort not found'}, status=status.HTTP_404_NOT_FOUND)

    if not _is_enrolled(request.user, cohort):
        return Response({'error': 'Enrollment required'}, status=status.HTTP_403_FORBIDDEN)

    batch = _user_batch(request.user, cohort)

    from django.db.models import Q as _Q
    qs_filter = _Q(cohort=cohort, batch__isnull=True)
    if batch is not None:
        qs_filter |= _Q(cohort=cohort, batch=batch)

    events = (
        ContentEvent.objects
        .filter(qs_filter)
        .select_related('lesson')
        .order_by('-date', '-created_at')
    )

    data = [
        {
            'id': e.id,
            'date': e.date.isoformat(),
            'event_type': e.event_type,
            'title': e.title,
            'lesson_id': e.lesson_id,
        }
        for e in events
    ]
    return Response({'events': data})


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def lesson_notes(request, cohort_slug, lesson_id):
    try:
        cohort = Cohort.objects.get(slug=cohort_slug, is_active=True)
    except Cohort.DoesNotExist:
        return Response({'error': 'Cohort not found'}, status=status.HTTP_404_NOT_FOUND)

    if not _is_enrolled(request.user, cohort):
        return Response({'error': 'Enrollment required'}, status=status.HTTP_403_FORBIDDEN)

    try:
        lesson = Lesson.objects.get(id=lesson_id, module__cohort=cohort, is_published=True)
    except Lesson.DoesNotExist:
        return Response({'error': 'Lesson not found'}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        notes = VideoNote.objects.filter(user=request.user, lesson=lesson)
        return Response({'notes': VideoNoteSerializer(notes, many=True).data})

    # POST — create a new note
    content = request.data.get('content', '').strip()
    timestamp = request.data.get('timestamp')

    if not content:
        return Response({'error': 'content is required'}, status=status.HTTP_400_BAD_REQUEST)
    if timestamp is None:
        return Response({'error': 'timestamp is required'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        timestamp = float(timestamp)
    except (TypeError, ValueError):
        return Response({'error': 'timestamp must be a number'}, status=status.HTTP_400_BAD_REQUEST)

    note = VideoNote.objects.create(
        user=request.user,
        lesson=lesson,
        cohort=cohort,
        content=content,
        timestamp=timestamp,
    )

    today = timezone.now().date()
    daily, _ = DailyActivity.objects.get_or_create(
        user=request.user, date=today, defaults={'lessons_completed': 0}
    )
    daily.lessons_completed += 1
    daily.save()

    return Response({'note': VideoNoteSerializer(note).data}, status=status.HTTP_201_CREATED)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_lesson_note(request, cohort_slug, lesson_id, note_id):
    try:
        note = VideoNote.objects.get(id=note_id, user=request.user, lesson_id=lesson_id)
    except VideoNote.DoesNotExist:
        return Response({'error': 'Note not found'}, status=status.HTTP_404_NOT_FOUND)
    note.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def notes_diary(request, cohort_slug):
    try:
        cohort = Cohort.objects.get(slug=cohort_slug, is_active=True)
    except Cohort.DoesNotExist:
        return Response({'error': 'Cohort not found'}, status=status.HTTP_404_NOT_FOUND)

    if not _is_enrolled(request.user, cohort):
        return Response({'error': 'Enrollment required'}, status=status.HTTP_403_FORBIDDEN)

    notes = (
        VideoNote.objects
        .filter(user=request.user, cohort=cohort)
        .select_related('lesson')
        .order_by('lesson__module__order', 'lesson__order', 'timestamp')
    )
    return Response({'notes': VideoNoteSerializer(notes, many=True).data})


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def lesson_discussion(request, cohort_slug, lesson_id):
    try:
        cohort = Cohort.objects.get(slug=cohort_slug, is_active=True)
    except Cohort.DoesNotExist:
        return Response({'error': 'Cohort not found'}, status=status.HTTP_404_NOT_FOUND)

    if not _is_enrolled(request.user, cohort):
        return Response({'error': 'Enrollment required'}, status=status.HTTP_403_FORBIDDEN)

    try:
        lesson = Lesson.objects.get(id=lesson_id, module__cohort=cohort, is_published=True)
    except Lesson.DoesNotExist:
        return Response({'error': 'Lesson not found'}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'GET':
        posts = (
            LessonPost.objects
            .filter(lesson=lesson)
            .prefetch_related('replies', 'replies__user', 'upvoted_by')
            .select_related('user')
        )
        return Response({'posts': LessonPostSerializer(posts, many=True, context={'request': request}).data})

    content = request.data.get('content', '').strip()
    if not content:
        return Response({'error': 'content is required'}, status=status.HTTP_400_BAD_REQUEST)

    post = LessonPost.objects.create(user=request.user, lesson=lesson, content=content)
    return Response(
        {'post': LessonPostSerializer(post, context={'request': request}).data},
        status=status.HTTP_201_CREATED,
    )


@api_view(['PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def edit_or_delete_lesson_post(request, cohort_slug, lesson_id, post_id):
    # Fetch the post by ID only — never trust any user identifier from the request body.
    # Ownership is determined exclusively from request.user (set by JWT authentication).
    try:
        post = LessonPost.objects.get(id=post_id, lesson_id=lesson_id)
    except LessonPost.DoesNotExist:
        return Response({'error': 'Post not found'}, status=status.HTTP_404_NOT_FOUND)
    
    if request.method == 'DELETE':
        # Admins can delete any post; students only their own.
        if not request.user.is_staff and post.user_id != request.user.pk:
            return Response({'error': 'You do not have permission to delete this post.'}, status=status.HTTP_403_FORBIDDEN)
        post.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

   # PATCH — only the post owner can edit (no admin override).
    if post.user_id != request.user.pk:
        return Response({'error': 'You do not have permission to edit this post.'}, status=status.HTTP_403_FORBIDDEN)
    content = request.data.get('content', '').strip()
    if not content:
        return Response({'error': 'content is required'}, status=status.HTTP_400_BAD_REQUEST)
    if len(content) > 5000:
        return Response({'error': 'content too long (max 5000 characters)'}, status=status.HTTP_400_BAD_REQUEST)

    post.content = content
    post.edit_count += 1
    post.save()
    return Response(
        {'post': LessonPostSerializer(post, context={'request': request}).data}
    )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def lesson_post_reply(request, cohort_slug, lesson_id, post_id):
    try:
        cohort = Cohort.objects.get(slug=cohort_slug, is_active=True)
    except Cohort.DoesNotExist:
        return Response({'error': 'Cohort not found'}, status=status.HTTP_404_NOT_FOUND)

    if not _is_enrolled(request.user, cohort):
        return Response({'error': 'Enrollment required'}, status=status.HTTP_403_FORBIDDEN)

    try:
        post = LessonPost.objects.get(id=post_id, lesson_id=lesson_id, lesson__module__cohort=cohort)
    except LessonPost.DoesNotExist:
        return Response({'error': 'Post not found'}, status=status.HTTP_404_NOT_FOUND)

    content = request.data.get('content', '').strip()
    if not content:
        return Response({'error': 'content is required'}, status=status.HTTP_400_BAD_REQUEST)

    reply = LessonReply.objects.create(user=request.user, post=post, content=content)
    return Response(
        {'reply': LessonReplySerializer(reply, context={'request': request}).data},
        status=status.HTTP_201_CREATED,
    )


@api_view(['PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def edit_or_delete_lesson_reply(request, cohort_slug, lesson_id, post_id, reply_id):
    # Fetch the reply by ID only — never trust any user identifier from the request body.
    # Ownership is determined exclusively from request.user (set by JWT authentication).
    try:
        reply = LessonReply.objects.get(id=reply_id, post_id=post_id)
    except LessonReply.DoesNotExist:
        return Response({'error': 'Reply not found'}, status=status.HTTP_404_NOT_FOUND)
    if request.method == 'DELETE':
        # Admins can delete any reply; students only their own.
        if not request.user.is_staff and reply.user_id != request.user.pk:
            return Response({'error': 'You do not have permission to delete this reply.'}, status=status.HTTP_403_FORBIDDEN)
        reply.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    # PATCH — only the reply owner can edit (no admin override).
    if reply.user_id != request.user.pk:
        return Response({'error': 'You do not have permission to edit this reply.'}, status=status.HTTP_403_FORBIDDEN)
    if reply.edit_count >= 2:
        return Response(
            {'error': 'Edit limit reached. Replies can only be edited 2 times.'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    content = request.data.get('content', '').strip()
    if not content:
        return Response({'error': 'content is required'}, status=status.HTTP_400_BAD_REQUEST)
    if len(content) > 5000:
        return Response({'error': 'content too long (max 5000 characters)'}, status=status.HTTP_400_BAD_REQUEST)

    reply.content = content
    reply.edit_count += 1
    reply.save()
    return Response(
        {'reply': LessonReplySerializer(reply, context={'request': request}).data}
    )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def upvote_lesson_post(request, cohort_slug, lesson_id, post_id):
    try:
        cohort = Cohort.objects.get(slug=cohort_slug, is_active=True)
    except Cohort.DoesNotExist:
        return Response({'error': 'Cohort not found'}, status=status.HTTP_404_NOT_FOUND)

    if not _is_enrolled(request.user, cohort):
        return Response({'error': 'Enrollment required'}, status=status.HTTP_403_FORBIDDEN)

    try:
        post = LessonPost.objects.get(id=post_id, lesson_id=lesson_id, lesson__module__cohort=cohort)
    except LessonPost.DoesNotExist:
        return Response({'error': 'Post not found'}, status=status.HTTP_404_NOT_FOUND)

    if post.upvoted_by.filter(pk=request.user.pk).exists():
        post.upvoted_by.remove(request.user)
        upvoted = False
    else:
        post.upvoted_by.add(request.user)
        upvoted = True

    return Response({'upvoted': upvoted, 'upvoteCount': post.upvoted_by.count()})


@api_view(['GET'])
@permission_classes([IsAdminUser])
def admin_curriculum_detail(request, cohort_slug):
    try:
        cohort = Cohort.objects.get(slug=cohort_slug)
    except Cohort.DoesNotExist:
        return Response({'error': 'Cohort not found'}, status=status.HTTP_404_NOT_FOUND)

    modules = Module.objects.filter(cohort=cohort).prefetch_related(
        'batches',
        'lessons',
        'lessons__video',
        'lessons__notes',
        'lessons__mcqs',
    )
    serializer = ModuleAdminSerializer(modules, many=True, context={'request': request})

    return Response({
        'cohort': {'id': cohort.id, 'name': cohort.name, 'slug': cohort.slug},
        'isEnrolled': True,
        'modules': serializer.data,
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def search_index(request, cohort_slug):
    items = []
    
    if cohort_slug == 'all':
        if not request.user.is_authenticated:
            return Response({'items': []})
        
        # Get all active cohorts the user is enrolled in
        enrolled_cohort_ids = request.user.enrollments.filter(
            status__in=['active', 'completed']
        ).values_list('cohort_id', flat=True)
        
        cohorts = Cohort.objects.filter(
            is_active=True,
            id__in=enrolled_cohort_ids
        )
    else:
        try:
            cohorts = [Cohort.objects.get(slug=cohort_slug, is_active=True)]
        except Cohort.DoesNotExist:
            return Response({'error': 'Cohort not found'}, status=status.HTTP_404_NOT_FOUND)

    for cohort in cohorts:
        enrolled = _is_enrolled(request.user, cohort)
        batch = _user_batch(request.user, cohort)
        modules = _module_queryset(cohort, batch)

        for module in modules:
            for lesson in module.lessons.all():
                if not lesson.is_published:
                    continue
                    
                # If student is not enrolled and lesson isn't free preview, skip
                if not enrolled and not lesson.is_free_preview:
                    continue
                    
                items.append({
                    'id': f"lesson-{lesson.id}",
                    'type': lesson.lesson_type,  # video, notes, mcq, mixed
                    'title': lesson.title,
                    'lessonId': lesson.id,
                    'moduleId': module.id,
                    'moduleTitle': module.title,
                    'cohortSlug': cohort.slug,
                })
                
                if hasattr(lesson, 'video') and lesson.video.title and lesson.video.title != lesson.title:
                    items.append({
                        'id': f"video-{lesson.video.id}",
                        'type': 'video',
                        'title': lesson.video.title,
                        'lessonId': lesson.id,
                        'moduleId': module.id,
                        'moduleTitle': module.title,
                        'cohortSlug': cohort.slug,
                    })
                
                for note in lesson.notes.all():
                    if note.title and note.title != lesson.title:
                        items.append({
                            'id': f"note-{note.id}",
                            'type': 'notes',
                            'title': note.title,
                            'lessonId': lesson.id,
                            'moduleId': module.id,
                            'moduleTitle': module.title,
                            'cohortSlug': cohort.slug,
                        })

    return Response({'items': items})


@api_view(['POST'])
@permission_classes([IsAdminUser])
def sync_video_to_stream(request, video_id):

    try:
        video = Video.objects.get(pk=video_id)
    except Video.DoesNotExist:
        return Response({'error': 'Video not found'}, status=status.HTTP_404_NOT_FOUND)

    if video.provider != 'stream':
        return Response(
            {'error': "Video.provider must be 'stream' to sync to Cloudflare Stream."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if not video.video_file:
        return Response({'error': 'Video has no uploaded file to sync.'}, status=status.HTTP_400_BAD_REQUEST)

    Video.objects.filter(pk=video_id).update(upload_status='pending')
    from .tasks import sync_video_to_stream as sync_video_to_stream_task
    sync_video_to_stream_task.delay(video_id)

    return Response({'uploadStatus': 'pending'})


@csrf_exempt
@require_POST
def cloudflare_stream_webhook(request):

    from .services.cloudflare_stream import verify_webhook_signature

    signature = request.headers.get('Webhook-Signature', '')
    if not verify_webhook_signature(request.body, signature):
        logger.warning('Rejected Cloudflare Stream webhook with invalid signature')
        return JsonResponse({'error': 'invalid signature'}, status=403)

    try:
        payload = json.loads(request.body)
    except (json.JSONDecodeError, TypeError):
        return JsonResponse({'error': 'invalid JSON'}, status=400)

    stream_uid = payload.get('uid')
    if not stream_uid:
        return JsonResponse({'error': 'missing uid'}, status=400)

    try:
        video = Video.objects.get(provider_video_id=stream_uid, provider='stream')
    except Video.DoesNotExist:
        logger.warning('Cloudflare Stream webhook for unknown video uid=%s', stream_uid)
        return JsonResponse({'ok': True})  # ack anyway — nothing to retry

    state = (payload.get('status') or {}).get('state')
    update_fields = {}

    if payload.get('readyToStream') or state == 'ready':
        update_fields['upload_status'] = 'ready'
        storage_meta = dict(video.storage_meta or {})
        storage_meta['stream_uid'] = stream_uid
        storage_meta['ready_at'] = timezone.now().isoformat()
        update_fields['storage_meta'] = storage_meta
        if payload.get('duration') and video.duration_seconds == 0:
            update_fields['duration_seconds'] = int(payload['duration'])
        if payload.get('thumbnail') and not video.thumbnail_url:
            update_fields['thumbnail_url'] = payload['thumbnail']
    elif state == 'error':
        update_fields['upload_status'] = 'failed'

    if update_fields:
        Video.objects.filter(pk=video.pk).update(**update_fields)

    return JsonResponse({'ok': True})
