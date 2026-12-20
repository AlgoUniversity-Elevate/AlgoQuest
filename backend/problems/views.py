# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from analytics import events as analytics_events, track
from cohorts.models import Cohort
from config.throttling import CodeSubmissionThrottle
from enrollments.models import Enrollment
from progress.models import DailyActivity, UserStreak

from .judge import MAX_CODE_LENGTH, JudgeConfigurationError, get_available_languages, judge_code
from .models import Problem, ProblemSheet, ProblemSolve, Submission
from .plagiarism import run_plagiarism_hook

VALID_LANGUAGES = {choice[0] for choice in Submission.LANGUAGE_CHOICES}


def _err(message: str, code_status: int = status.HTTP_400_BAD_REQUEST, code: str | None = None):
    payload = {'error': message}
    if code:
        payload['code'] = code
    return Response(payload, status=code_status)


def _require_cohort_access(request, cohort_slug: str):
    try:
        cohort = Cohort.objects.get(slug=cohort_slug, is_active=True)
    except Cohort.DoesNotExist:
        return None, _err('Cohort not found.', status.HTTP_404_NOT_FOUND)

    if request.user.is_staff:
        return cohort, None

    enrolled = Enrollment.objects.filter(
        user=request.user,
        cohort=cohort,
        status__in=['active', 'completed'],
    ).exists()
    if not enrolled:
        return None, _err(
            'You must be enrolled in this cohort to access coding problems.',
            status.HTTP_403_FORBIDDEN,
            'enrollment_required',
        )
    return cohort, None


def _get_problem(request, cohort, problem_slug: str):
    qs = Problem.objects.filter(cohort=cohort, slug=problem_slug).select_related('lesson')
    if not request.user.is_staff:
        qs = qs.filter(is_published=True)
    return qs.first()


def _serialize_submission(sub: Submission, include_code: bool = False, include_plagiarism: bool = False) -> dict:
    data = {
        'id': sub.id,
        'problemSlug': sub.problem.slug,
        'problemTitle': sub.problem.title,
        'language': sub.language,
        'verdict': sub.verdict,
        'passedTests': sub.passed_tests,
        'totalTests': sub.total_tests,
        'executionTimeMs': sub.execution_time_ms,
        'errorMessage': sub.error_message,
        'testResults': sub.test_results,
        'createdAt': sub.created_at.isoformat(),
    }
    if include_code:
        data['code'] = sub.code
    if include_plagiarism:
        data['plagiarismStatus'] = sub.plagiarism_status
        data['plagiarismScore'] = sub.plagiarism_score
        data['plagiarismMeta'] = sub.plagiarism_meta
    return data


def _update_activity_and_streak(user):
    today = timezone.now().date()
    daily, _ = DailyActivity.objects.get_or_create(
        user=user,
        date=today,
        defaults={'lessons_completed': 0},
    )
    daily.save(update_fields=['lessons_completed'])

    streak, _ = UserStreak.objects.get_or_create(user=user)
    if streak.last_active_date != today:
        if streak.last_active_date == today - timedelta(days=1):
            streak.current_streak += 1
        else:
            streak.current_streak = 1
        streak.longest_streak = max(streak.longest_streak, streak.current_streak)
        streak.last_active_date = today
        streak.total_active_days += 1
        if streak.current_streak >= 7 and not streak.week_unlocked_at:
            streak.week_unlocked_at = timezone.now()
        if streak.current_streak >= 30 and not streak.month_unlocked_at:
            streak.month_unlocked_at = timezone.now()
        streak.save()


def _validate_code_payload(data):
    code = data.get('code')
    language = (data.get('language') or Submission.LANG_PYTHON).strip().lower()
    if not isinstance(code, str) or not code.strip():
        return None, None, _err('Code cannot be empty.')
    if len(code) > MAX_CODE_LENGTH:
        return None, None, _err(f'Code exceeds maximum length of {MAX_CODE_LENGTH} characters.')
    if language not in VALID_LANGUAGES:
        return None, None, _err(f'Unsupported language "{language}".')
    return code, language, None


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def problem_list(request, cohort_slug):
    """GET /api/problems/cohort/<slug> — list coding problems with filters & progress."""
    cohort, err = _require_cohort_access(request, cohort_slug)
    if err:
        return err

    qs = Problem.objects.filter(cohort=cohort).select_related('lesson').annotate(
        total_submissions=Count('submissions', distinct=True),
        accepted_submissions=Count(
            'submissions',
            filter=Q(submissions__verdict=Submission.VERDICT_AC),
            distinct=True,
        ),
        solve_count=Count('solves', distinct=True),
    )
    if not request.user.is_staff:
        qs = qs.filter(is_published=True)

    all_cohort_problems = list(qs)
    all_problem_ids = [p.id for p in all_cohort_problems]

    solved_ids = set(
        ProblemSolve.objects.filter(
            user=request.user,
            problem_id__in=all_problem_ids,
        ).values_list('problem_id', flat=True)
    )
    attempted_ids = set(
        Submission.objects.filter(
            user=request.user,
            problem_id__in=all_problem_ids,
        ).values_list('problem_id', flat=True)
    ) - solved_ids

    # Summary stats across the cohort (before user filters)
    summary = {
        'total': len(all_cohort_problems),
        'solved': len(solved_ids),
        'easy': {'total': 0, 'solved': 0},
        'medium': {'total': 0, 'solved': 0},
        'hard': {'total': 0, 'solved': 0},
    }
    tag_set = set()
    for p in all_cohort_problems:
        if p.difficulty in summary:
            summary[p.difficulty]['total'] += 1
            if p.id in solved_ids:
                summary[p.difficulty]['solved'] += 1
        tag_set.update(p.clean_tags())

    # Apply filters
    difficulty = (request.query_params.get('difficulty') or '').strip().lower()
    tag = (request.query_params.get('tag') or '').strip().lower()
    status_filter = (request.query_params.get('status') or '').strip().lower()
    sheet_slug = (request.query_params.get('sheet') or '').strip()
    lesson_id = request.query_params.get('lesson')
    search = (request.query_params.get('search') or '').strip().lower()

    sheet_problem_ids = None
    if sheet_slug:
        sheet_qs = ProblemSheet.objects.filter(cohort=cohort, slug=sheet_slug)
        if not request.user.is_staff:
            sheet_qs = sheet_qs.filter(is_published=True)
        sheet = sheet_qs.first()
        if not sheet:
            return _err('Problem sheet not found.', status.HTTP_404_NOT_FOUND)
        sheet_problem_ids = list(
            sheet.items.order_by('order', 'id').values_list('problem_id', flat=True)
        )

    filtered = []
    for p in all_cohort_problems:
        if difficulty in ('easy', 'medium', 'hard') and p.difficulty != difficulty:
            continue
        p_tags = p.clean_tags()
        if tag and tag not in [t.lower() for t in p_tags]:
            continue
        p_status = 'solved' if p.id in solved_ids else ('attempted' if p.id in attempted_ids else 'unsolved')
        if status_filter in ('solved', 'attempted', 'unsolved') and p_status != status_filter:
            continue
        if sheet_problem_ids is not None and p.id not in sheet_problem_ids:
            continue
        if lesson_id and str(p.lesson_id or '') != str(lesson_id):
            continue
        if search and search not in p.title.lower() and not any(search in t.lower() for t in p_tags):
            continue

        acceptance = (
            round(p.accepted_submissions / p.total_submissions * 100, 1)
            if p.total_submissions > 0
            else None
        )
        filtered.append({
            'id': p.id,
            'slug': p.slug,
            'title': p.title,
            'difficulty': p.difficulty,
            'tags': p_tags,
            'points': p.effective_points(),
            'status': p_status,
            'acceptanceRate': acceptance,
            'solveCount': p.solve_count,
            'totalSubmissions': p.total_submissions,
            'lessonId': p.lesson_id,
            'lessonTitle': p.lesson.title if p.lesson_id else None,
            'isPublished': p.is_published,
        })

    if sheet_problem_ids is not None:
        order_index = {pid: i for i, pid in enumerate(sheet_problem_ids)}
        filtered.sort(key=lambda item: order_index.get(item['id'], 999999))

    # Sheets list for quick filtering
    sheets_qs = ProblemSheet.objects.filter(cohort=cohort).prefetch_related('items__problem')
    if not request.user.is_staff:
        sheets_qs = sheets_qs.filter(is_published=True)
    sheets_data = []
    for sh in sheets_qs:
        items = [
            it.problem_id for it in sh.items.all()
            if request.user.is_staff or it.problem.is_published
        ]
        sheets_data.append({
            'id': sh.id,
            'slug': sh.slug,
            'title': sh.title,
            'description': sh.description,
            'dueAt': sh.due_at.isoformat() if sh.due_at else None,
            'lessonId': sh.lesson_id,
            'problemCount': len(items),
            'solvedCount': sum(1 for pid in items if pid in solved_ids),
        })

    return Response({
        'cohort': {'id': cohort.id, 'name': cohort.name, 'slug': cohort.slug},
        'problems': filtered,
        'sheets': sheets_data,
        'tags': sorted(tag_set),
        'summary': summary,
        'availableLanguages': get_available_languages(),
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def sheet_list(request, cohort_slug):
    """GET /api/problems/cohort/<slug>/sheets — list per-cohort problem sheets."""
    cohort, err = _require_cohort_access(request, cohort_slug)
    if err:
        return err

    qs = ProblemSheet.objects.filter(cohort=cohort).select_related('lesson').prefetch_related('items__problem')
    if not request.user.is_staff:
        qs = qs.filter(is_published=True)

    solved_ids = set(
        ProblemSolve.objects.filter(
            user=request.user,
            problem__cohort=cohort,
        ).values_list('problem_id', flat=True)
    )

    data = []
    for sh in qs:
        items = [
            it for it in sh.items.all()
            if request.user.is_staff or it.problem.is_published
        ]
        data.append({
            'id': sh.id,
            'slug': sh.slug,
            'title': sh.title,
            'description': sh.description,
            'dueAt': sh.due_at.isoformat() if sh.due_at else None,
            'lessonId': sh.lesson_id,
            'lessonTitle': sh.lesson.title if sh.lesson_id else None,
            'problemCount': len(items),
            'solvedCount': sum(1 for it in items if it.problem_id in solved_ids),
            'problems': [
                {
                    'slug': it.problem.slug,
                    'title': it.problem.title,
                    'difficulty': it.problem.difficulty,
                    'points': it.problem.effective_points(),
                    'solved': it.problem_id in solved_ids,
                }
                for it in items
            ],
        })

    return Response({'sheets': data})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def problem_detail(request, cohort_slug, problem_slug):
    """GET /api/problems/cohort/<slug>/<problem_slug> — problem statement & sample tests."""
    cohort, err = _require_cohort_access(request, cohort_slug)
    if err:
        return err

    problem = _get_problem(request, cohort, problem_slug)
    if not problem:
        return _err('Problem not found.', status.HTTP_404_NOT_FOUND)

    all_tests = list(problem.test_cases.all())
    sample_tests = [
        {
            'id': tc.id,
            'input': tc.input_data,
            'expectedOutput': tc.expected_output,
            'explanation': tc.explanation,
        }
        for tc in all_tests
        if tc.is_sample
    ]
    hidden_count = sum(1 for tc in all_tests if not tc.is_sample)

    solved = ProblemSolve.objects.filter(user=request.user, problem=problem).exists()
    attempted = (
        not solved
        and Submission.objects.filter(user=request.user, problem=problem).exists()
    )
    can_view_editorial = solved or request.user.is_staff

    total_subs = Submission.objects.filter(problem=problem).count()
    ac_subs = Submission.objects.filter(problem=problem, verdict=Submission.VERDICT_AC).count()
    acceptance = round(ac_subs / total_subs * 100, 1) if total_subs > 0 else None

    return Response({
        'problem': {
            'id': problem.id,
            'slug': problem.slug,
            'title': problem.title,
            'statement': problem.statement,
            'inputFormat': problem.input_format,
            'outputFormat': problem.output_format,
            'constraints': problem.constraints,
            'difficulty': problem.difficulty,
            'tags': problem.clean_tags(),
            'points': problem.effective_points(),
            'timeLimitMs': problem.time_limit_ms,
            'memoryLimitMb': problem.memory_limit_mb,
            'starterCode': problem.get_starter_code(),
            'sampleTests': sample_tests,
            'hiddenTestCount': hidden_count,
            'totalTestCount': len(all_tests),
            'lessonId': problem.lesson_id,
            'lessonTitle': problem.lesson.title if problem.lesson_id else None,
            'status': 'solved' if solved else ('attempted' if attempted else 'unsolved'),
            'editorial': problem.editorial if can_view_editorial else None,
            'editorialLocked': bool(problem.editorial) and not can_view_editorial,
            'acceptanceRate': acceptance,
            'solveCount': ProblemSolve.objects.filter(problem=problem).count(),
            'availableLanguages': get_available_languages(),
        },
        'cohort': {'id': cohort.id, 'name': cohort.name, 'slug': cohort.slug},
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@throttle_classes([CodeSubmissionThrottle])
def run_code(request, cohort_slug, problem_slug):
    """POST /api/problems/cohort/<slug>/<problem_slug>/run — test against sample cases only."""
    cohort, err = _require_cohort_access(request, cohort_slug)
    if err:
        return err

    problem = _get_problem(request, cohort, problem_slug)
    if not problem:
        return _err('Problem not found.', status.HTTP_404_NOT_FOUND)

    code, language, payload_err = _validate_code_payload(request.data)
    if payload_err:
        return payload_err

    sample_tests = list(problem.test_cases.filter(is_sample=True))
    if not sample_tests:
        return _err('No sample test cases available for this problem.')

    try:
        result = judge_code(
            code=code,
            language=language,
            test_cases=sample_tests,
            time_limit_ms=problem.time_limit_ms,
            memory_limit_mb=problem.memory_limit_mb,
        )
    except JudgeConfigurationError as exc:
        return _err(str(exc), status.HTTP_400_BAD_REQUEST, 'judge_unavailable')

    return Response(result.to_dict())


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@throttle_classes([CodeSubmissionThrottle])
def submit_code(request, cohort_slug, problem_slug):
    """POST /api/problems/cohort/<slug>/<problem_slug>/submit — grade against all test cases."""
    cohort, err = _require_cohort_access(request, cohort_slug)
    if err:
        return err

    problem = _get_problem(request, cohort, problem_slug)
    if not problem:
        return _err('Problem not found.', status.HTTP_404_NOT_FOUND)

    code, language, payload_err = _validate_code_payload(request.data)
    if payload_err:
        return payload_err

    all_tests = list(problem.test_cases.all())
    if not all_tests:
        return _err('No test cases configured for this problem.', status.HTTP_400_BAD_REQUEST)

    try:
        result = judge_code(
            code=code,
            language=language,
            test_cases=all_tests,
            time_limit_ms=problem.time_limit_ms,
            memory_limit_mb=problem.memory_limit_mb,
        )
    except JudgeConfigurationError as exc:
        return _err(str(exc), status.HTTP_400_BAD_REQUEST, 'judge_unavailable')

    public_results = [t.to_public_dict() for t in result.test_results]

    submission = Submission.objects.create(
        problem=problem,
        user=request.user,
        language=language,
        code=code,
        verdict=result.verdict,
        passed_tests=result.passed_tests,
        total_tests=result.total_tests,
        execution_time_ms=result.execution_time_ms,
        error_message=result.error_message,
        test_results=public_results,
    )

    first_solve = False
    points_awarded = 0
    if result.verdict == Submission.VERDICT_AC:
        try:
            with transaction.atomic():
                _, created = ProblemSolve.objects.get_or_create(
                    user=request.user,
                    problem=problem,
                    defaults={
                        'first_submission': submission,
                        'points_awarded': problem.effective_points(),
                    },
                )
                first_solve = created
                if created:
                    points_awarded = problem.effective_points()
        except IntegrityError:
            first_solve = False

        if first_solve:
            _update_activity_and_streak(request.user)
            track(
                analytics_events.CODING_PROBLEM_SOLVED,
                user=request.user,
                request=request,
                properties={
                    'cohort_slug': cohort.slug,
                    'problem_slug': problem.slug,
                    'difficulty': problem.difficulty,
                    'points': points_awarded,
                    'language': language,
                },
            )

        # Lightweight plagiarism hook for accepted solutions (staff-only metadata)
        run_plagiarism_hook(submission)

    track(
        analytics_events.CODING_PROBLEM_SUBMITTED,
        user=request.user,
        request=request,
        properties={
            'cohort_slug': cohort.slug,
            'problem_slug': problem.slug,
            'difficulty': problem.difficulty,
            'verdict': result.verdict,
            'language': language,
            'execution_time_ms': result.execution_time_ms,
        },
    )

    payload = _serialize_submission(submission, include_code=False, include_plagiarism=False)
    payload['firstSolve'] = first_solve
    payload['pointsAwarded'] = points_awarded
    payload['editorialUnlocked'] = bool(
        problem.editorial and (result.verdict == Submission.VERDICT_AC or request.user.is_staff)
    )
    return Response({'submission': payload}, status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def submission_history(request, cohort_slug, problem_slug):
    """GET /api/problems/cohort/<slug>/<problem_slug>/submissions — user's own history."""
    cohort, err = _require_cohort_access(request, cohort_slug)
    if err:
        return err

    problem = _get_problem(request, cohort, problem_slug)
    if not problem:
        return _err('Problem not found.', status.HTTP_404_NOT_FOUND)

    subs = (
        Submission.objects.filter(problem=problem, user=request.user)
        .select_related('problem')
        .order_by('-created_at')[:50]
    )
    return Response({
        'submissions': [_serialize_submission(s, include_code=True, include_plagiarism=False) for s in subs],
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def submission_detail(request, submission_id):
    """GET /api/problems/submissions/<id> — single submission (owner or staff)."""
    try:
        sub = Submission.objects.select_related('problem__cohort').get(pk=submission_id)
    except Submission.DoesNotExist:
        return _err('Submission not found.', status.HTTP_404_NOT_FOUND)

    is_owner = sub.user_id == request.user.id
    if not (is_owner or request.user.is_staff):
        return _err('Submission not found.', status.HTTP_404_NOT_FOUND)

    return Response({
        'submission': _serialize_submission(
            sub,
            include_code=True,
            include_plagiarism=request.user.is_staff,
        ),
    })
