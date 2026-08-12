"""
Idempotent local-dev/QA seed for end-to-end Weekly Learning Recap testing.

Creates real, quiz-bearing Lesson + MCQ content under the existing System
Design cohort so that testuser@algoelevate.ai can genuinely answer quizzes
through the actual product UI, giving progress.module_performance real
distinct-lesson evidence to compute against (up to "stronger" evidence with
4+ real lessons per module) -- rather than fabricating MCQAttempt rows
directly, which would test aggregation but not a real student workflow.

This command creates NO MCQAttempt rows and calls no AI. See
progress/tests.py for evidence/trend unit coverage, and (for an operator
doing manual QA) submit real attempts through the app itself, or the
`/api/progress/lesson/<id>/mcq` endpoint, after running this command.

Usage:
    python manage.py seed_weekly_recap_qa            # create/verify (idempotent)
    python manage.py seed_weekly_recap_qa --cleanup   # remove only this data
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

TEST_EMAIL = "testuser@algoelevate.ai"
COHORT_SLUG = "system-design"

# A prefix used by no other seed data in the repo: create_test_user.py uses
# "[E2E]", and the pre-existing undocumented local "Sample Topic" modules use
# "[Seed]" (see the Phase-7 audit -- that content has no reproducible source
# anywhere in the codebase). This one is reserved for Weekly-Recap-QA-only
# content, so it can always be found and removed unambiguously without ever
# touching real curriculum, the E2E fixture, or the other local seed data.
QA_MARKER = "[Weekly QA]"

# 3 modules x 4 real, quiz-bearing lessons -- 4 distinct lessons per module
# is what progress.module_performance.MIN_LESSONS_FOR_STRONGER_EVIDENCE
# requires to reach evidence_strength="stronger" (see that module -- NOT
# reproduced or altered here, only relied upon as a read-only threshold this
# dataset is sized to satisfy). Simple, valid, developer-learning questions;
# clearly marked as QA/dev seed data, not real curriculum.
MODULES = [
    {
        "title": f"{QA_MARKER} Arrays & Hashing",
        "order": 201,
        "lessons": [
            {
                "title": "Time Complexity Basics",
                "question": "What is the time complexity of accessing an element in an array by index?",
                "options": ["O(1)", "O(n)", "O(log n)", "O(n^2)"],
                "correct_answer": 0,
                "explanation": "Array indexing is direct memory-offset access, independent of array size.",
            },
            {
                "title": "Two-Sum with Hash Maps",
                "question": "Using a hash map, what is the average time complexity of solving the Two Sum problem?",
                "options": ["O(n^2)", "O(n)", "O(log n)", "O(1)"],
                "correct_answer": 1,
                "explanation": "A single pass with O(1) average hash map lookups gives O(n) overall.",
            },
            {
                "title": "Array Traversal Patterns",
                "question": "Which technique uses two indices moving toward each other to solve array problems in O(n)?",
                "options": ["Binary search", "Two-pointer", "Recursion", "Memoization"],
                "correct_answer": 1,
                "explanation": "The two-pointer technique scans from both ends inward in a single linear pass.",
            },
            {
                "title": "Hash Map Collision Handling",
                "question": "Which strategy resolves hash map collisions by storing multiple entries in the same bucket?",
                "options": ["Binary search", "Tabulation", "Chaining", "Two-pointer traversal"],
                "correct_answer": 2,
                "explanation": "Chaining stores colliding entries in a linked list (or similar) within the same bucket.",
            },
        ],
    },
    {
        "title": f"{QA_MARKER} Graph Traversal (BFS & DFS)",
        "order": 202,
        "lessons": [
            {
                "title": "Graph Representations",
                "question": "Which data structure is commonly used to represent a graph's edges efficiently?",
                "options": ["Sorted array", "Adjacency list", "Hash set of strings", "Linked list of integers"],
                "correct_answer": 1,
                "explanation": "An adjacency list stores each node's neighbors compactly, sized to the number of edges.",
            },
            {
                "title": "Breadth-First Search",
                "question": "Which data structure does Breadth-First Search use to visit nodes level by level?",
                "options": ["Stack", "Queue", "Heap", "Set"],
                "correct_answer": 1,
                "explanation": "BFS uses a FIFO queue so nodes are visited in increasing distance from the start.",
            },
            {
                "title": "Depth-First Search",
                "question": "Which data structure (explicit or via recursion) does Depth-First Search rely on?",
                "options": ["Queue", "Stack", "Priority queue", "Hash map"],
                "correct_answer": 1,
                "explanation": "DFS follows one path as deep as possible, matching LIFO stack behavior (or the call stack).",
            },
            {
                "title": "Cycle Detection",
                "question": (
                    "In a directed graph, which DFS state indicates a node currently on the recursion "
                    "stack, signaling a cycle if revisited?"
                ),
                "options": ["Unvisited (white)", "Visited (black)", "Visiting (gray)", "Queued"],
                "correct_answer": 2,
                "explanation": "Revisiting a 'gray' (in-progress) node means a back edge exists -- a cycle.",
            },
        ],
    },
    {
        "title": f"{QA_MARKER} Dynamic Programming",
        "order": 203,
        "lessons": [
            {
                "title": "Memoization vs Tabulation",
                "question": "Which dynamic programming approach solves subproblems top-down and caches results?",
                "options": ["Tabulation", "Memoization", "Greedy", "Backtracking"],
                "correct_answer": 1,
                "explanation": "Memoization recurses top-down, caching each subproblem's result the first time it's solved.",
            },
            {
                "title": "Fibonacci & Overlapping Subproblems",
                "question": "What DP property lets Fibonacci be computed in O(n) instead of exponential time?",
                "options": ["Sorted input", "Overlapping subproblems", "Graph connectivity", "Binary search"],
                "correct_answer": 1,
                "explanation": "Naive recursion recomputes the same subproblems repeatedly; caching them makes it linear.",
            },
            {
                "title": "0/1 Knapsack Pattern",
                "question": "In the 0/1 Knapsack problem, each item can be used at most how many times?",
                "options": ["Twice", "Unlimited times", "Once", "Zero times"],
                "correct_answer": 2,
                "explanation": "'0/1' means each item is either excluded (0) or included exactly once (1).",
            },
            {
                "title": "Longest Common Subsequence",
                "question": "The Longest Common Subsequence problem is typically solved using a DP table indexed by what?",
                "options": ["Alphabet letters only", "Positions in both strings", "Hash values", "Sorted substrings"],
                "correct_answer": 1,
                "explanation": "dp[i][j] represents the LCS length using the first i and j characters of each string.",
            },
        ],
    },
]


class Command(BaseCommand):
    help = (
        "Idempotent QA seed for Weekly Learning Recap end-to-end testing: creates "
        "real, quiz-bearing modules/lessons/MCQs (answerable through the actual "
        "product UI) under the existing System Design cohort, clearly marked with "
        "the '[Weekly QA]' prefix. Creates no MCQAttempt rows and calls no AI. "
        "Safe to run repeatedly. Use --cleanup to remove only this command's data."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--cleanup",
            action="store_true",
            help="Remove only the '[Weekly QA]'-marked modules/lessons/MCQs. Never touches other data.",
        )

    def handle(self, *args, **options):
        if options["cleanup"]:
            self._cleanup()
            return
        cohort = self._get_cohort()
        self._ensure_enrollment(cohort)
        self._seed_modules(cohort)

    def _get_cohort(self):
        from cohorts.models import Cohort

        try:
            return Cohort.objects.get(slug=COHORT_SLUG)
        except Cohort.DoesNotExist:
            raise CommandError(
                f"Cohort '{COHORT_SLUG}' does not exist yet -- run `python manage.py seed_data` first."
            )

    def _ensure_enrollment(self, cohort):
        from enrollments.models import Enrollment

        User = get_user_model()
        try:
            user = User.objects.get(email=TEST_EMAIL)
        except User.DoesNotExist:
            raise CommandError(
                f"{TEST_EMAIL} does not exist yet -- run `python manage.py create_test_user` first."
            )

        enrollment, created = Enrollment.objects.get_or_create(
            user=user, cohort=cohort,
            defaults={"amount": 0, "status": "active", "payment_id": "weekly_qa", "order_id": "weekly_qa"},
        )
        if not created and enrollment.status != "active":
            enrollment.status = "active"
            enrollment.save(update_fields=["status"])
        verb = "Created" if created else "Verified"
        self.stdout.write(f"{verb} enrollment: {TEST_EMAIL} in '{cohort.name}'")

    def _seed_modules(self, cohort):
        from curriculum.models import MCQ, Lesson, Module

        module_count = lesson_count = mcq_count = 0

        for module_data in MODULES:
            module, m_created = Module.objects.get_or_create(
                cohort=cohort, title=module_data["title"],
                defaults={"order": module_data["order"], "is_published": True},
            )
            if not module.is_published:
                module.is_published = True
                module.save(update_fields=["is_published"])
            module_count += 1
            self.stdout.write(self.style.SUCCESS(
                f"{'Created' if m_created else 'Verified'} module: {module.title}"
            ))

            for order, lesson_data in enumerate(module_data["lessons"], start=1):
                lesson, l_created = Lesson.objects.get_or_create(
                    module=module, title=lesson_data["title"],
                    defaults={"order": order, "lesson_type": "mcq", "is_published": True},
                )
                dirty_fields = []
                if not lesson.is_published:
                    lesson.is_published = True
                    dirty_fields.append("is_published")
                if lesson.lesson_type != "mcq":
                    lesson.lesson_type = "mcq"
                    dirty_fields.append("lesson_type")
                if dirty_fields:
                    lesson.save(update_fields=dirty_fields)
                lesson_count += 1

                mcq, mcq_created = MCQ.objects.get_or_create(
                    lesson=lesson, question=lesson_data["question"],
                    defaults={
                        "options": lesson_data["options"],
                        "correct_answer": lesson_data["correct_answer"],
                        "explanation": lesson_data["explanation"],
                        "order": 1,
                    },
                )
                mcq_count += 1
                self.stdout.write(
                    f"  {'Created' if l_created else 'Verified'} lesson "
                    f"+ {'created' if mcq_created else 'verified'} MCQ: {lesson.title}"
                )

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(
            f"Done: {module_count} module(s), {lesson_count} lesson(s), {mcq_count} MCQ(s) verified."
        ))

    def _cleanup(self):
        from curriculum.models import Module

        try:
            cohort = self._get_cohort()
        except CommandError:
            self.stdout.write("Cohort not found -- nothing to clean up.")
            return

        qs = Module.objects.filter(cohort=cohort, title__startswith=QA_MARKER)
        titles = list(qs.values_list("title", flat=True))
        if not titles:
            self.stdout.write("No '[Weekly QA]' modules found -- nothing to clean up.")
            return

        # CASCADE on Lesson.module and MCQ.lesson removes the lessons/MCQs too.
        # Enrollment and the user account are intentionally left untouched --
        # they aren't QA content created by this command, just a prerequisite.
        deleted, _ = qs.delete()
        self.stdout.write(self.style.SUCCESS(
            f"Removed {len(titles)} module(s) (lessons/MCQs cascaded): {titles}"
        ))
