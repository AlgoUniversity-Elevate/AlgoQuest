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
from ai_gateway.services import generate_completion
from ai_gateway.exceptions import AiGatewayError
import json
from .models import Module, Lesson, ContentEvent, VideoNote, LessonPost, LessonReply, GeneratedQuizQuestion, GeneratedQuizAttempt
from .serializers import ModuleSerializer, ModuleAdminSerializer, LessonSerializer, VideoNoteSerializer, LessonPostSerializer, LessonReplySerializer, GeneratedQuizQuestionSerializer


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
# ==============================================================================
# AI QUIZ GENERATOR ENDPOINTS
# ==============================================================================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def generate_quiz(request, lesson_id):
    """
    POST /api/curriculum/lessons/<lesson_id>/generate-quiz
    
    Flow:
    1. Deduplication Check: Checks if a quiz already exists for (user, lesson).
       If found, returns the existing quiz questions without re-calling AI.
    2. Context Gathering: Compiles lesson title, description, notes, and transcript.
    3. AI Gateway Request: Prompt Nvidia NIM LLM to generate 10 quiz questions (MCQ + True/False).
    4. Robust Parsing & Normalization: Sanitizes LLM output variations (string vs int indices, option text matching).
    5. Persistence: Saves questions to database and returns serialized questions (with correct_answer hidden).
    """
    try:
        lesson = Lesson.objects.get(id=lesson_id)
    except Lesson.DoesNotExist:
        return Response({'error': 'Lesson not found'}, status=status.HTTP_404_NOT_FOUND)

    # 1. Deduplication: Return existing generated quiz for this user and lesson if available
    existing_questions = GeneratedQuizQuestion.objects.filter(user=request.user, lesson=lesson).order_by('order')
    if existing_questions.exists():
        return Response({'questions': GeneratedQuizQuestionSerializer(existing_questions, many=True).data})

    # 2. Gather context
    context_text = f"Lesson Title: {lesson.title}\n"
    if lesson.description:
        context_text += f"Description: {lesson.description}\n"
    for note in lesson.notes.all():
        context_text += f"Notes Title: {note.title}\n"
    
    # 3. Call AI Gateway
    system_prompt = (
        "You are an expert AI teaching assistant. Your task is to generate exactly 10 quiz questions "
        "based on the provided lesson context. Prioritize the lecture transcript, notes, lesson content, and learning objectives.\n"
        "Include an appropriate mix of Multiple Choice (exactly 4 options) and True/False (exactly 2 options) questions.\n\n"
        "Return ONLY a valid JSON object matching this exact schema, with no surrounding text or markdown blocks:\n"
        "{\n"
        "  \"questions\": [\n"
        "    {\n"
        "      \"question\": \"Question text here\",\n"
        "      \"question_type\": \"mcq\" OR \"true_false\",\n"
        "      \"options\": [\"Option 1\", \"Option 2\", ...],\n"
        "      \"correct_answer\": <integer index of correct option>,\n"
        "      \"explanation\": \"Brief explanation of the answer\"\n"
        "    }\n"
        "  ]\n"
        "}"
    )

    try:
        reply = generate_completion([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Here is the lesson content:\n\n{context_text}"}
        ])
    except AiGatewayError as e:
        return Response({'error': "Unable to generate quiz. Please try again."}, status=status.HTTP_400_BAD_REQUEST)

    # 4. Parse & Validate
    cleaned_reply = reply.strip()
    if cleaned_reply.startswith("```json"):
        cleaned_reply = cleaned_reply[7:]
    if cleaned_reply.startswith("```"):
        cleaned_reply = cleaned_reply[3:]
    if cleaned_reply.endswith("```"):
        cleaned_reply = cleaned_reply[:-3]
    cleaned_reply = cleaned_reply.strip()

    try:
        parsed = json.loads(cleaned_reply, strict=False)
        questions_data = parsed.get("questions", [])
        if not questions_data or len(questions_data) == 0:
            raise ValueError("No questions found in AI response")
            
        valid_questions = []
        for idx, q in enumerate(questions_data):
            if not isinstance(q, dict):
                continue
                
            question_text = q.get("question") or q.get("title") or q.get("prompt")
            if not question_text:
                continue

            q_type = str(q.get("question_type", "")).lower()
            options = q.get("options")
            if not isinstance(options, list):
                options = []
            options = [str(o) for o in options]

            if q_type in ["true_false", "true/false", "tf", "boolean"]:
                q_type = "true_false"
                if len(options) != 2:
                    options = ["True", "False"]
            else:
                q_type = "mcq"
                if len(options) < 2:
                    continue

            correct = q.get("correct_answer")
            correct_idx = 0
            if isinstance(correct, int):
                correct_idx = correct
            elif isinstance(correct, str):
                if correct.isdigit():
                    correct_idx = int(correct)
                else:
                    matched = False
                    for o_idx, opt in enumerate(options):
                        if opt.strip().lower() == correct.strip().lower():
                            correct_idx = o_idx
                            matched = True
                            break
                    if not matched:
                        correct_idx = 0
            
            if correct_idx < 0 or correct_idx >= len(options):
                correct_idx = 0

            explanation = q.get("explanation") or "Based on lecture content."

            valid_questions.append({
                "question": question_text,
                "question_type": q_type,
                "options": options,
                "correct_answer": correct_idx,
                "explanation": explanation
            })
            
        if not valid_questions:
            raise ValueError("No valid questions could be extracted from AI response")
            
    except Exception as e:
        import traceback
        traceback.print_exc()
        return Response({'error': 'Unable to generate quiz. Please try again.'}, status=status.HTTP_400_BAD_REQUEST)

    # 5. Save and Return
    created_questions = []
    for idx, q_data in enumerate(valid_questions):
        created_questions.append(GeneratedQuizQuestion(
            user=request.user,
            lesson=lesson,
            question=q_data["question"],
            question_type=q_data["question_type"],
            options=q_data["options"],
            correct_answer=q_data["correct_answer"],
            explanation=q_data["explanation"],
            order=idx
        ))
        
    GeneratedQuizQuestion.objects.bulk_create(created_questions)
    
    saved_questions = GeneratedQuizQuestion.objects.filter(user=request.user, lesson=lesson).order_by('order')
    # The serializer automatically excludes correct_answer and explanation
    return Response({'questions': GeneratedQuizQuestionSerializer(saved_questions, many=True).data})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def evaluate_quiz(request, lesson_id):
    """
    POST /api/curriculum/lessons/<lesson_id>/evaluate-quiz
    
    Evaluates student submitted quiz answers securely on the backend:
    - Compares student answers against hidden `correct_answer` stored in GeneratedQuizQuestion.
    - Saves attempt score to GeneratedQuizAttempt model for user history tracking.
    - Returns final score, percentage, correct answer index, and explanation per question.
    """
    try:
        lesson = Lesson.objects.get(id=lesson_id)
    except Lesson.DoesNotExist:
        return Response({'error': 'Lesson not found'}, status=status.HTTP_404_NOT_FOUND)

    answers = request.data.get('answers', [])
    if not isinstance(answers, list):
        return Response({'error': 'answers must be a list of objects'}, status=status.HTTP_400_BAD_REQUEST)

    # Fetch questions for this user/lesson
    questions = list(GeneratedQuizQuestion.objects.filter(user=request.user, lesson=lesson).order_by('order'))
    if not questions:
        return Response({'error': 'Quiz not generated yet'}, status=status.HTTP_404_NOT_FOUND)

    # Build a lookup map of id -> question for fast checking
    q_map = {q.id: q for q in questions}
    
    score = 0
    results = []
    
    for ans in answers:
        q_id = ans.get('question_id')
        selected = ans.get('selected_index')
        
        q_obj = q_map.get(q_id)
        if q_obj:
            is_correct = (q_obj.correct_answer == selected)
            if is_correct:
                score += 1
                
            results.append({
                "question_id": q_id,
                "selected_index": selected,
                "correct_answer": q_obj.correct_answer,
                "is_correct": is_correct,
                "explanation": q_obj.explanation
            })

    total_questions = len(questions)
    
    # Save attempt
    attempt = GeneratedQuizAttempt.objects.create(
        user=request.user,
        lesson=lesson,
        score=score,
        total_questions=total_questions
    )
    
    return Response({
        "score": score,
        "total_questions": total_questions,
        "percentage": round((score / total_questions) * 100) if total_questions > 0 else 0,
        "results": results
    })
