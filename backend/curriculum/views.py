from django.db.models import Q
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response

from cohorts.models import Cohort
from enrollments.models import Enrollment
from batches.models import BatchEnrollment
from progress.models import DailyActivity
from .models import Module, Lesson, ContentEvent, VideoNote, LessonPost, LessonReply
from .serializers import ModuleSerializer, ModuleAdminSerializer, LessonSerializer, VideoNoteSerializer, LessonPostSerializer, LessonReplySerializer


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
    ActivityEvent.objects.create(
        user=request.user, date=today,
        event_type=ActivityEvent.TYPE_NOTE,
        label=lesson.title,
    )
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


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_lesson_post(request, cohort_slug, lesson_id, post_id):
    try:
        post = LessonPost.objects.get(id=post_id, lesson_id=lesson_id, user=request.user)
    except LessonPost.DoesNotExist:
        return Response({'error': 'Post not found'}, status=status.HTTP_404_NOT_FOUND)
    post.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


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


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def delete_lesson_reply(request, cohort_slug, lesson_id, post_id, reply_id):
    try:
        reply = LessonReply.objects.get(id=reply_id, post_id=post_id, user=request.user)
    except LessonReply.DoesNotExist:
        return Response({'error': 'Reply not found'}, status=status.HTTP_404_NOT_FOUND)
    reply.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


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
