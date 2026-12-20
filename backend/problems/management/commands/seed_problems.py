# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Seed sample auto-graded coding problems and a starter sheet for active cohorts."""
from django.core.management.base import BaseCommand

from cohorts.models import Cohort
from problems.models import Problem, ProblemSheet, ProblemSheetItem, TestCase

SAMPLE_PROBLEMS = [
    {
        'slug': 'two-sum',
        'title': 'Two Sum',
        'difficulty': 'easy',
        'tags': ['arrays', 'hash-map'],
        'points': 15,
        'order': 1,
        'statement': (
            'Given an integer `n`, a target integer `target`, and an array of `n` integers, '
            'find two distinct indices `i < j` such that `nums[i] + nums[j] == target`.\n\n'
            'It is guaranteed that exactly one valid pair exists.'
        ),
        'input_format': (
            '- First line: two space-separated integers `n` and `target`.\n'
            '- Second line: `n` space-separated integers `nums[0..n-1]`.'
        ),
        'output_format': 'Print two space-separated 0-based indices `i j` with `i < j`.',
        'constraints': '- `2 <= n <= 10^5`\n- `-10^9 <= nums[i], target <= 10^9`',
        'editorial': (
            '### Hash Map Approach — O(n) time, O(n) space\n\n'
            'Iterate through the array while storing each seen value and its index in a dictionary. '
            'For the current value `x`, check if `target - x` is already present. If so, print its '
            'stored index followed by the current index.\n\n'
            '```python\n'
            'import sys\n'
            'data = list(map(int, sys.stdin.read().split()))\n'
            'n, target = data[0], data[1]\n'
            'nums = data[2:2+n]\n'
            'seen = {}\n'
            'for i, x in enumerate(nums):\n'
            '    need = target - x\n'
            '    if need in seen:\n'
            '        print(seen[need], i)\n'
            '        break\n'
            '    seen[x] = i\n'
            '```'
        ),
        'starter_code': {
            'python': (
                'import sys\n\n'
                'def solve() -> None:\n'
                '    data = list(map(int, sys.stdin.read().split()))\n'
                '    if not data:\n'
                '        return\n'
                '    n, target = data[0], data[1]\n'
                '    nums = data[2:2 + n]\n'
                '    # Print two 0-based indices i j such that nums[i] + nums[j] == target\n\n'
                "if __name__ == '__main__':\n"
                '    solve()\n'
            ),
        },
        'tests': [
            ('4 9\n2 7 11 15\n', '0 1', 'nums[0] + nums[1] = 2 + 7 = 9.', True),
            ('3 6\n3 2 4\n', '1 2', 'nums[1] + nums[2] = 2 + 4 = 6.', True),
            ('2 6\n3 3\n', '0 1', '', False),
            ('5 -1\n-3 4 2 -5 10\n', '0 2', '', False),
        ],
    },
    {
        'slug': 'valid-parentheses',
        'title': 'Valid Parentheses',
        'difficulty': 'medium',
        'tags': ['strings', 'stack'],
        'points': 30,
        'order': 2,
        'statement': (
            'Given a string `s` containing only the characters `(`, `)`, `{`, `}`, `[`, and `]`, '
            'determine if the input string is valid.\n\n'
            'A string is valid if every open bracket is closed by the same type of bracket in the correct order.'
        ),
        'input_format': 'A single line containing the bracket string `s`.',
        'output_format': 'Print `YES` if the string is valid, otherwise `NO`.',
        'constraints': '- `1 <= len(s) <= 10^5`',
        'editorial': (
            '### Stack Approach — O(n) time, O(n) space\n\n'
            'Push opening brackets onto a stack. For each closing bracket, verify the stack is non-empty '
            'and the top matches its corresponding opening bracket. At the end, the stack must be empty.\n\n'
            '```python\n'
            'import sys\n'
            's = sys.stdin.read().strip()\n'
            'pairs = {")": "(", "]": "[", "}": "{"}\n'
            'stack = []\n'
            'ok = True\n'
            'for ch in s:\n'
            '    if ch in "([{":\n'
            '        stack.append(ch)\n'
            '    elif not stack or stack.pop() != pairs.get(ch):\n'
            '        ok = False\n'
            '        break\n'
            'print("YES" if ok and not stack else "NO")\n'
            '```'
        ),
        'starter_code': {
            'python': (
                'import sys\n\n'
                'def solve() -> None:\n'
                '    s = sys.stdin.read().strip()\n'
                '    # Print YES or NO\n\n'
                "if __name__ == '__main__':\n"
                '    solve()\n'
            ),
        },
        'tests': [
            ('()[]{}\n', 'YES', 'All brackets open and close in order.', True),
            ('(]\n', 'NO', 'Mismatched bracket types.', True),
            ('{[()]}\n', 'YES', '', False),
            ('(((\n', 'NO', '', False),
            ('){}\n', 'NO', '', False),
        ],
    },
    {
        'slug': 'longest-increasing-subsequence',
        'title': 'Longest Increasing Subsequence',
        'difficulty': 'hard',
        'tags': ['dp', 'binary-search'],
        'points': 50,
        'order': 3,
        'statement': (
            'Given an integer array `nums` of length `n`, return the length of the '
            'longest strictly increasing subsequence.'
        ),
        'input_format': (
            '- First line: integer `n`.\n'
            '- Second line: `n` space-separated integers.'
        ),
        'output_format': 'Print a single integer: the length of the longest strictly increasing subsequence.',
        'constraints': '- `1 <= n <= 10^5`\n- `-10^9 <= nums[i] <= 10^9`',
        'editorial': (
            '### Patience Sorting (Binary Search) — O(n log n) time, O(n) space\n\n'
            'Maintain a list `tails` where `tails[k]` is the smallest ending value of any strictly '
            'increasing subsequence of length `k + 1`. Use `bisect_left` to replace or extend.\n\n'
            '```python\n'
            'import bisect, sys\n'
            'data = list(map(int, sys.stdin.read().split()))\n'
            'nums = data[1:1 + data[0]]\n'
            'tails = []\n'
            'for x in nums:\n'
            '    i = bisect.bisect_left(tails, x)\n'
            '    if i == len(tails):\n'
            '        tails.append(x)\n'
            '    else:\n'
            '        tails[i] = x\n'
            'print(len(tails))\n'
            '```'
        ),
        'starter_code': {
            'python': (
                'import sys\n\n'
                'def solve() -> None:\n'
                '    data = list(map(int, sys.stdin.read().split()))\n'
                '    if not data:\n'
                '        return\n'
                '    n = data[0]\n'
                '    nums = data[1:1 + n]\n'
                '    # Print length of longest strictly increasing subsequence\n\n'
                "if __name__ == '__main__':\n"
                '    solve()\n'
            ),
        },
        'tests': [
            ('8\n10 9 2 5 3 7 101 18\n', '4', 'One LIS is [2, 3, 7, 101].', True),
            ('4\n7 7 7 7\n', '1', 'Subsequence must be strictly increasing.', True),
            ('6\n0 1 0 3 2 3\n', '4', '', False),
            ('5\n5 4 3 2 1\n', '1', '', False),
        ],
    },
]


class Command(BaseCommand):
    help = 'Seed sample auto-graded coding problems and a starter sheet for active cohorts.'

    def add_arguments(self, parser):
        parser.add_argument('--cohort', type=str, default='', help='Optional cohort slug to seed.')

    def handle(self, *args, **options):
        slug = options['cohort'].strip()
        cohorts = Cohort.objects.filter(slug=slug) if slug else Cohort.objects.filter(is_active=True)
        if not cohorts.exists():
            self.stdout.write(self.style.WARNING('No matching cohorts found.'))
            return

        total_created = 0
        for cohort in cohorts:
            sheet, _ = ProblemSheet.objects.get_or_create(
                cohort=cohort,
                slug='core-dsa-warmup',
                defaults={
                    'title': 'Core DSA Warmup',
                    'description': 'Foundational auto-graded coding problems to practice arrays, stacks, and DP.',
                    'order': 1,
                    'is_published': True,
                },
            )
            for spec in SAMPLE_PROBLEMS:
                problem, created = Problem.objects.get_or_create(
                    cohort=cohort,
                    slug=spec['slug'],
                    defaults={
                        'title': spec['title'],
                        'statement': spec['statement'],
                        'input_format': spec['input_format'],
                        'output_format': spec['output_format'],
                        'constraints': spec['constraints'],
                        'editorial': spec['editorial'],
                        'difficulty': spec['difficulty'],
                        'tags': spec['tags'],
                        'starter_code': spec['starter_code'],
                        'points': spec['points'],
                        'order': spec['order'],
                        'is_published': True,
                    },
                )
                if created:
                    total_created += 1
                    for order, (inp, exp, expl, is_sample) in enumerate(spec['tests'], start=1):
                        TestCase.objects.create(
                            problem=problem,
                            input_data=inp,
                            expected_output=exp,
                            explanation=expl,
                            is_sample=is_sample,
                            order=order,
                        )
                ProblemSheetItem.objects.get_or_create(
                    sheet=sheet,
                    problem=problem,
                    defaults={'order': spec['order']},
                )

        self.stdout.write(self.style.SUCCESS(f'Seeded {total_created} coding problems across {cohorts.count()} cohort(s).'))
