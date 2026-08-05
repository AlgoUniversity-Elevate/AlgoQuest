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

from django.db import transaction
from django.db.models import Count, Avg, Max, Min, Q
from .models import Assignment, AssignmentSubmission, SubmissionAttempt
from .serializers import AssignmentSerializer, MentorAssignmentSerializer, AssignmentSubmissionSerializer

@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def module_assignments(request, cohort_slug, module_id):
    try:
        cohort = Cohort.objects.get(slug=cohort_slug, is_active=True)
        module = Module.objects.get(id=module_id, cohort=cohort)
    except (Cohort.DoesNotExist, Module.DoesNotExist):
        return Response({'error': 'Not found'}, status=status.HTTP_404_NOT_FOUND)

    is_staff = request.user.is_staff

    if request.method == 'GET':
        if not (is_staff or _is_enrolled(request.user, cohort)):
            return Response({'error': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
        
        assignments = Assignment.objects.filter(module=module)
        if not is_staff:
            assignments = assignments.filter(published_at__lte=timezone.now())

        serializer_class = MentorAssignmentSerializer if is_staff else AssignmentSerializer
        if is_staff:
            assignments = assignments.annotate(
                total_submissions=Count('submissions'),
            )
            for a in assignments:
                enrolled = Enrollment.objects.filter(cohort=cohort, status='active').count()
                graded = a.submissions.filter(graded_at__isnull=False).count()
                a.precalculated_stats = {
                    'total_enrolled': enrolled,
                    'total_submitted': a.total_submissions,
                    'graded_count': graded,
                    'submission_rate': (a.total_submissions / enrolled * 100) if enrolled > 0 else 0,
                }

        return Response({'assignments': serializer_class(assignments, many=True, context={'request': request}).data})

    if request.method == 'POST':
        if not is_staff:
            return Response({'error': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
        
        data = request.data
        assignment = Assignment.objects.create(
            module=module,
            title=data.get('title'),
            description=data.get('description', ''),
            due_date=data.get('dueDate'),
            allow_late_submission=data.get('allowLateSubmission', True),
            max_marks=data.get('maxMarks', 100.00),
            created_by=request.user,
            published_at=data.get('publishedAt')
        )
        if 'attachment' in request.FILES:
            assignment.attachment = request.FILES['attachment']
            assignment.save()

        return Response({'assignment': MentorAssignmentSerializer(assignment, context={'request': request}).data}, status=status.HTTP_201_CREATED)

@api_view(['GET', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def assignment_detail_view(request, cohort_slug, assignment_id):
    try:
        cohort = Cohort.objects.get(slug=cohort_slug, is_active=True)
        assignment = Assignment.objects.get(id=assignment_id, module__cohort=cohort)
    except (Cohort.DoesNotExist, Assignment.DoesNotExist):
        return Response({'error': 'Not found'}, status=status.HTTP_404_NOT_FOUND)

    is_staff = request.user.is_staff

    if request.method == 'GET':
        if not is_staff and not _is_enrolled(request.user, cohort):
            return Response({'error': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)
        
        if not is_staff and (not assignment.published_at or assignment.published_at > timezone.now()):
            return Response({'error': 'Assignment not available'}, status=status.HTTP_403_FORBIDDEN)

        if is_staff:
            enrolled = Enrollment.objects.filter(cohort=cohort, status='active').count()
            subs = assignment.submissions.all()
            total_sub = subs.count()
            graded = subs.filter(graded_at__isnull=False)
            graded_count = graded.count()
            late_count = sum(1 for s in subs if s.latest_attempt and s.latest_attempt.submitted_at > assignment.due_date)
            avg_marks = graded.aggregate(Avg('obtained_marks'))['obtained_marks__avg'] or 0
            max_marks = graded.aggregate(Max('obtained_marks'))['obtained_marks__max'] or 0
            min_marks = graded.aggregate(Min('obtained_marks'))['obtained_marks__min'] or 0

            assignment.precalculated_stats = {
                'total_enrolled': enrolled,
                'total_submitted': total_sub,
                'pending_grading': total_sub - graded_count,
                'late_submissions': late_count,
                'graded_count': graded_count,
                'submission_rate': (total_sub / enrolled * 100) if enrolled > 0 else 0,
                'avg_marks': avg_marks,
                'highest_marks': max_marks,
                'lowest_marks': min_marks,
            }
            serializer = MentorAssignmentSerializer(assignment, context={'request': request})
        else:
            serializer = AssignmentSerializer(assignment, context={'request': request})

        return Response({'assignment': serializer.data})

    if request.method in ['PATCH', 'DELETE']:
        if not is_staff:
            return Response({'error': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)

        if request.method == 'DELETE':
            assignment.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

        if request.method == 'PATCH':
            data = request.data
            if 'title' in data: assignment.title = data['title']
            if 'description' in data: assignment.description = data['description']
            if 'dueDate' in data: assignment.due_date = data['dueDate']
            if 'allowLateSubmission' in data: assignment.allow_late_submission = data['allowLateSubmission']
            if 'maxMarks' in data: assignment.max_marks = data['maxMarks']
            if 'publishedAt' in data: assignment.published_at = data['publishedAt']
            if 'attachment' in request.FILES:
                assignment.attachment = request.FILES['attachment']
            
            assignment.save()
            return Response({'assignment': MentorAssignmentSerializer(assignment, context={'request': request}).data})


@api_view(['GET'])
@permission_classes([IsAdminUser])
def assignment_submissions(request, cohort_slug, assignment_id):
    try:
        cohort = Cohort.objects.get(slug=cohort_slug, is_active=True)
        assignment = Assignment.objects.get(id=assignment_id, module__cohort=cohort)
    except (Cohort.DoesNotExist, Assignment.DoesNotExist):
        return Response({'error': 'Not found'}, status=status.HTTP_404_NOT_FOUND)

    submissions = AssignmentSubmission.objects.filter(assignment=assignment).select_related('student', 'latest_attempt').prefetch_related('attempts')
    
    status_filter = request.query_params.get('status')
    search = request.query_params.get('search')
    graded_filter = request.query_params.get('graded')

    if search:
        submissions = submissions.filter(Q(student__first_name__icontains=search) | Q(student__last_name__icontains=search) | Q(student__email__icontains=search))
    if graded_filter == 'true':
        submissions = submissions.filter(graded_at__isnull=False)
    elif graded_filter == 'false':
        submissions = submissions.filter(graded_at__isnull=True)

    results = []
    for sub in submissions:
        sub_status = AssignmentSubmissionSerializer(sub).data['status']
        if status_filter and status_filter.upper() != sub_status:
            continue
        results.append(AssignmentSubmissionSerializer(sub, context={'request': request}).data)

    return Response({'submissions': results})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def submit_assignment(request, cohort_slug, assignment_id):
    try:
        cohort = Cohort.objects.get(slug=cohort_slug, is_active=True)
        assignment = Assignment.objects.get(id=assignment_id, module__cohort=cohort)
    except (Cohort.DoesNotExist, Assignment.DoesNotExist):
        return Response({'error': 'Not found'}, status=status.HTTP_404_NOT_FOUND)

    if not _is_enrolled(request.user, cohort):
        return Response({'error': 'Forbidden'}, status=status.HTTP_403_FORBIDDEN)

    now = timezone.now()
    if not assignment.published_at or assignment.published_at > now:
        return Response({'error': 'Assignment not available'}, status=status.HTTP_403_FORBIDDEN)

    is_late = now > assignment.due_date
    if is_late and not assignment.allow_late_submission:
        return Response({'error': 'Late submissions are not allowed'}, status=status.HTTP_400_BAD_REQUEST)

    with transaction.atomic():
        submission, created = AssignmentSubmission.objects.get_or_create(
            assignment=assignment,
            student=request.user,
        )

        attempt_count = submission.attempts.count()
        new_attempt_number = attempt_count + 1

        attempt = SubmissionAttempt.objects.create(
            submission=submission,
            attempt_number=new_attempt_number,
            text_answer=request.data.get('textAnswer', ''),
        )
        if 'fileUpload' in request.FILES:
            attempt.file_upload = request.FILES['fileUpload']
            attempt.save()

        submission.latest_attempt = attempt
        submission.graded_at = None
        submission.graded_by = None
        submission.obtained_marks = None
        submission.feedback = ''
        submission.save()

    return Response({'submission': AssignmentSubmissionSerializer(submission, context={'request': request}).data}, status=status.HTTP_201_CREATED)


@api_view(['PATCH'])
@permission_classes([IsAdminUser])
def grade_submission(request, cohort_slug, submission_id):
    try:
        cohort = Cohort.objects.get(slug=cohort_slug, is_active=True)
        submission = AssignmentSubmission.objects.get(id=submission_id, assignment__module__cohort=cohort)
    except (Cohort.DoesNotExist, AssignmentSubmission.DoesNotExist):
        return Response({'error': 'Not found'}, status=status.HTTP_404_NOT_FOUND)

    marks = request.data.get('obtainedMarks')
    feedback = request.data.get('feedback', '')

    if marks is None:
        return Response({'error': 'obtainedMarks required'}, status=status.HTTP_400_BAD_REQUEST)

    submission.obtained_marks = marks
    submission.feedback = feedback
    submission.graded_at = timezone.now()
    submission.graded_by = request.user
    submission.save()

    return Response({'submission': AssignmentSubmissionSerializer(submission, context={'request': request}).data})
