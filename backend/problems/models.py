# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Auto-graded coding problem models.

Concepts
--------
* ``Problem``          – a coding problem belonging to a cohort (optionally linked to a lesson).
* ``TestCase``         – sample or hidden stdin/stdout test case for a problem.
* ``ProblemSheet``     – curated per-cohort set of problems (optionally due-dated to complement #179 assignments).
* ``Submission``       – every graded code submission with verdict, runtime, redacted test results, and plagiarism metadata.
* ``ProblemSolve``     – first accepted submission per (user, problem) for progress & leaderboard scoring.
"""
from django.conf import settings
from django.db import models
from django.utils import timezone

DEFAULT_POINTS_BY_DIFFICULTY = {
    'easy': 15,
    'medium': 30,
    'hard': 50,
}

DEFAULT_STARTER_CODE = {
    'python': (
        "import sys\n\n"
        "def solve() -> None:\n"
        "    data = sys.stdin.read().strip()\n"
        "    # Write your solution here\n\n"
        "if __name__ == '__main__':\n"
        "    solve()\n"
    ),
    'cpp': (
        "#include <bits/stdc++.h>\n"
        "using namespace std;\n\n"
        "int main() {\n"
        "    ios::sync_with_stdio(false);\n"
        "    cin.tie(nullptr);\n"
        "    // Write your solution here\n"
        "    return 0;\n"
        "}\n"
    ),
    'java': (
        "import java.io.*;\n"
        "import java.util.*;\n\n"
        "public class Main {\n"
        "    public static void main(String[] args) throws Exception {\n"
        "        BufferedReader br = new BufferedReader(new InputStreamReader(System.in));\n"
        "        // Write your solution here\n"
        "    }\n"
        "}\n"
    ),
    'javascript': (
        "const fs = require('fs');\n"
        "const input = fs.readFileSync(0, 'utf8').trim();\n"
        "// Write your solution here\n"
    ),
}


class Problem(models.Model):
    DIFFICULTY_EASY = 'easy'
    DIFFICULTY_MEDIUM = 'medium'
    DIFFICULTY_HARD = 'hard'
    DIFFICULTY_CHOICES = [
        (DIFFICULTY_EASY, 'Easy'),
        (DIFFICULTY_MEDIUM, 'Medium'),
        (DIFFICULTY_HARD, 'Hard'),
    ]

    cohort = models.ForeignKey(
        'cohorts.Cohort',
        on_delete=models.CASCADE,
        related_name='coding_problems',
    )
    lesson = models.ForeignKey(
        'curriculum.Lesson',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='coding_problems',
        help_text='Optional lesson this problem reinforces.',
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=120)
    statement = models.TextField(help_text='Problem statement (Markdown supported).')
    input_format = models.TextField(blank=True, help_text='Input format description.')
    output_format = models.TextField(blank=True, help_text='Output format description.')
    constraints = models.TextField(blank=True, help_text='Constraints (Markdown supported).')
    editorial = models.TextField(
        blank=True,
        help_text='Solution explanation (hidden from students until solved).',
    )
    difficulty = models.CharField(
        max_length=10,
        choices=DIFFICULTY_CHOICES,
        default=DIFFICULTY_EASY,
        db_index=True,
    )
    tags = models.JSONField(
        default=list,
        blank=True,
        help_text='List of topic tags, e.g. ["arrays", "two-pointers"].',
    )
    starter_code = models.JSONField(
        default=dict,
        blank=True,
        help_text='Optional mapping of language key to starter snippet.',
    )
    time_limit_ms = models.PositiveIntegerField(
        default=2000,
        help_text='Per-test-case time limit in milliseconds.',
    )
    memory_limit_mb = models.PositiveIntegerField(
        default=128,
        help_text='Memory limit in megabytes (enforced on Linux/Judge0).',
    )
    points = models.PositiveIntegerField(
        default=0,
        help_text='Points awarded on first accepted solution (0 = default by difficulty: 15/30/50).',
    )
    order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'coding_problems'
        ordering = ['order', 'id']
        constraints = [
            models.UniqueConstraint(fields=['cohort', 'slug'], name='coding_problem_unique_slug_per_cohort'),
        ]

    def __str__(self):
        return f'[{self.cohort.slug}] {self.title} ({self.difficulty})'

    def effective_points(self) -> int:
        if self.points and self.points > 0:
            return self.points
        return DEFAULT_POINTS_BY_DIFFICULTY.get(self.difficulty, 15)

    def get_starter_code(self) -> dict:
        merged = dict(DEFAULT_STARTER_CODE)
        if isinstance(self.starter_code, dict):
            for lang, snippet in self.starter_code.items():
                if isinstance(snippet, str) and snippet.strip():
                    merged[lang] = snippet
        return merged

    def clean_tags(self) -> list:
        if not isinstance(self.tags, list):
            return []
        return [str(t).strip() for t in self.tags if str(t).strip()]

    def save(self, *args, **kwargs):
        if not self.points:
            self.points = DEFAULT_POINTS_BY_DIFFICULTY.get(self.difficulty, 15)
        super().save(*args, **kwargs)


class TestCase(models.Model):
    problem = models.ForeignKey(
        Problem,
        on_delete=models.CASCADE,
        related_name='test_cases',
    )
    input_data = models.TextField(blank=True, help_text='Standard input passed to the program.')
    expected_output = models.TextField(help_text='Expected standard output.')
    explanation = models.TextField(blank=True, help_text='Optional explanation shown for sample tests.')
    is_sample = models.BooleanField(
        default=False,
        help_text='Sample test cases are visible to students; hidden cases never leak I/O.',
    )
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'coding_problem_test_cases'
        ordering = ['order', 'id']

    def __str__(self):
        kind = 'Sample' if self.is_sample else 'Hidden'
        return f'{kind} test #{self.order or self.id} for {self.problem.slug}'


class ProblemSheet(models.Model):
    cohort = models.ForeignKey(
        'cohorts.Cohort',
        on_delete=models.CASCADE,
        related_name='problem_sheets',
    )
    lesson = models.ForeignKey(
        'curriculum.Lesson',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='problem_sheets',
        help_text='Optional lesson associated with this sheet.',
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=120)
    description = models.TextField(blank=True)
    due_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Optional deadline to complement classroom assignments (#179).',
    )
    order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=False, db_index=True)
    problems = models.ManyToManyField(
        Problem,
        through='ProblemSheetItem',
        related_name='sheets',
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'coding_problem_sheets'
        ordering = ['order', 'id']
        constraints = [
            models.UniqueConstraint(fields=['cohort', 'slug'], name='coding_sheet_unique_slug_per_cohort'),
        ]

    def __str__(self):
        return f'[{self.cohort.slug}] {self.title}'


class ProblemSheetItem(models.Model):
    sheet = models.ForeignKey(ProblemSheet, on_delete=models.CASCADE, related_name='items')
    problem = models.ForeignKey(Problem, on_delete=models.CASCADE, related_name='sheet_items')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'coding_problem_sheet_items'
        ordering = ['order', 'id']
        constraints = [
            models.UniqueConstraint(fields=['sheet', 'problem'], name='coding_sheet_unique_problem'),
        ]

    def __str__(self):
        return f'{self.sheet.slug} -> {self.problem.slug}'


class Submission(models.Model):
    LANG_PYTHON = 'python'
    LANG_CPP = 'cpp'
    LANG_JAVA = 'java'
    LANG_JAVASCRIPT = 'javascript'
    LANGUAGE_CHOICES = [
        (LANG_PYTHON, 'Python 3'),
        (LANG_CPP, 'C++'),
        (LANG_JAVA, 'Java'),
        (LANG_JAVASCRIPT, 'JavaScript (Node.js)'),
    ]

    VERDICT_PENDING = 'PENDING'
    VERDICT_AC = 'AC'
    VERDICT_WA = 'WA'
    VERDICT_TLE = 'TLE'
    VERDICT_RE = 'RE'
    VERDICT_CE = 'CE'
    VERDICT_CHOICES = [
        (VERDICT_PENDING, 'Pending'),
        (VERDICT_AC, 'Accepted'),
        (VERDICT_WA, 'Wrong Answer'),
        (VERDICT_TLE, 'Time Limit Exceeded'),
        (VERDICT_RE, 'Runtime Error'),
        (VERDICT_CE, 'Compilation Error'),
    ]

    PLAGIARISM_UNCHECKED = 'unchecked'
    PLAGIARISM_CLEAN = 'clean'
    PLAGIARISM_FLAGGED = 'flagged'
    PLAGIARISM_STATUS_CHOICES = [
        (PLAGIARISM_UNCHECKED, 'Unchecked'),
        (PLAGIARISM_CLEAN, 'Clean'),
        (PLAGIARISM_FLAGGED, 'Flagged'),
    ]

    problem = models.ForeignKey(
        Problem,
        on_delete=models.CASCADE,
        related_name='submissions',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='coding_submissions',
    )
    language = models.CharField(max_length=20, choices=LANGUAGE_CHOICES, default=LANG_PYTHON)
    code = models.TextField()
    verdict = models.CharField(max_length=10, choices=VERDICT_CHOICES, default=VERDICT_PENDING, db_index=True)
    passed_tests = models.PositiveIntegerField(default=0)
    total_tests = models.PositiveIntegerField(default=0)
    execution_time_ms = models.PositiveIntegerField(null=True, blank=True)
    error_message = models.TextField(blank=True)
    test_results = models.JSONField(default=list, blank=True)

    # Plagiarism hook metadata (admin/staff inspection only; never exposed to students)
    plagiarism_status = models.CharField(
        max_length=16,
        choices=PLAGIARISM_STATUS_CHOICES,
        default=PLAGIARISM_UNCHECKED,
        db_index=True,
    )
    plagiarism_score = models.FloatField(null=True, blank=True)
    plagiarism_meta = models.JSONField(default=dict, blank=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'coding_problem_submissions'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'problem', '-created_at']),
            models.Index(fields=['problem', 'verdict']),
        ]

    def __str__(self):
        return f'{self.user.email} — {self.problem.slug} [{self.verdict}]'


class ProblemSolve(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='coding_solves',
    )
    problem = models.ForeignKey(
        Problem,
        on_delete=models.CASCADE,
        related_name='solves',
    )
    first_submission = models.ForeignKey(
        Submission,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='first_solves',
    )
    points_awarded = models.PositiveIntegerField(default=0)
    solved_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        db_table = 'coding_problem_solves'
        ordering = ['-solved_at']
        constraints = [
            models.UniqueConstraint(fields=['user', 'problem'], name='coding_one_solve_per_user_problem'),
        ]

    def __str__(self):
        return f'{self.user.email} solved {self.problem.slug} (+{self.points_awarded})'
