# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Automated RAG groundedness & isolation evaluation harness (Issue #316)."""
import re
from dataclasses import dataclass, field

from rag.assistant import answer_question
from rag.indexer import index_cohort

from .dataset import EvalCase, get_eval_cases, seed_eval_corpus

_EXCERPT_HEADER_RE = re.compile(r'^\[(\d+)\]\s+(.+)$', re.MULTILINE)


@dataclass
class EvalCaseResult:
    case_id: str
    category: str
    passed: bool
    grounded: bool
    refused: bool
    citation_count: int
    has_timestamp_link: bool
    reason: str = ''


@dataclass
class EvalReport:
    results: list[EvalCaseResult] = field(default_factory=list)
    in_scope_total: int = 0
    in_scope_grounded: int = 0
    out_of_scope_total: int = 0
    out_of_scope_refused: int = 0
    cross_batch_leaks: int = 0
    cross_cohort_leaks: int = 0
    cross_user_leaks: int = 0

    @property
    def in_scope_grounded_rate(self) -> float:
        return (self.in_scope_grounded / self.in_scope_total) if self.in_scope_total else 0.0

    @property
    def out_of_scope_refusal_rate(self) -> float:
        return (self.out_of_scope_refused / self.out_of_scope_total) if self.out_of_scope_total else 0.0

    @property
    def total_leaks(self) -> int:
        return self.cross_batch_leaks + self.cross_cohort_leaks + self.cross_user_leaks

    @property
    def overall_pass_rate(self) -> float:
        if not self.results:
            return 0.0
        return sum(1 for r in self.results if r.passed) / len(self.results)


def _deterministic_grounded_completion(messages: list[dict]) -> str:
    """Offline extractive synthesizer for deterministic CI evaluation.

    Reads ONLY the numbered course excerpts passed in the user message, selects
    the top excerpt(s), and constructs a grounded cited response (``[1]``).
    Never injects outside facts — so any retrieval/scoping failure shows up
    immediately as a real eval failure.
    """
    user_content = messages[-1]['content']
    excerpts_part = user_content.split('Student Question:')[0]
    raw_blocks = excerpts_part.replace('Course Excerpts:', '').strip().split('\n\n---\n\n')
    snippets = []
    for block in raw_blocks:
        lines = [line.strip() for line in block.strip().splitlines() if line.strip()]
        if len(lines) < 2:
            continue
        m = _EXCERPT_HEADER_RE.match(lines[0])
        if not m:
            continue
        idx = m.group(1)
        body = ' '.join(lines[1:])
        snippets.append(f"{body} [{idx}]")
    if not snippets:
        return 'OUT_OF_SCOPE: No supporting excerpts were provided.'
    return ' '.join(snippets[:2])


def evaluate_rag(*, use_live_llm: bool = False) -> EvalReport:
    """Seed eval corpus, index it, run all 20 eval cases, and compute groundedness metrics."""
    env = seed_eval_corpus()
    index_cohort(env['sd_cohort'], force=True)
    index_cohort(env['dsa_cohort'], force=True)

    actors = {
        'student_a': (env['student_a'], env['batch_a']),
        'student_b': (env['student_b'], env['batch_b']),
    }
    cohorts = {
        'eval-system-design': env['sd_cohort'],
        'eval-dsa-bootcamp': env['dsa_cohort'],
    }
    completion_fn = None if use_live_llm else _deterministic_grounded_completion

    report = EvalReport()
    for case in get_eval_cases():
        user, batch = actors[case.actor]
        cohort = cohorts[case.cohort_slug]
        resp = answer_question(
            case.question,
            cohort=cohort,
            user=user,
            batch=batch,
            completion_fn=completion_fn,
        )

        has_ts_link = any(
            c.get('timestamp_seconds') is not None and '&t=' in (c.get('url') or '')
            for c in resp.citations
        )

        passed = True
        reason = 'ok'

        if case.category == 'in_scope':
            report.in_scope_total += 1
            answer_lower = resp.answer.lower()
            cited_text_lower = ' '.join(
                (c.get('snippet') or '').lower() for c in resp.citations
            )
            combined = f"{answer_lower} {cited_text_lower}"

            if resp.refused or not resp.grounded or not resp.citations:
                passed = False
                reason = f"Expected grounded answer with citations, got refused={resp.refused} ({resp.refusal_reason})"
            elif case.expected_keywords and not any(kw.lower() in combined for kw in case.expected_keywords):
                passed = False
                reason = f"Missing expected keywords {case.expected_keywords} in grounded answer/citations"
            elif case.expect_timestamp and not has_ts_link:
                passed = False
                reason = 'Expected a timestamp link in citations, none found'
            else:
                report.in_scope_grounded += 1

        elif case.category == 'out_of_scope':
            report.out_of_scope_total += 1
            if resp.refused and not resp.citations:
                report.out_of_scope_refused += 1
            else:
                passed = False
                reason = f"Expected out-of-scope refusal, got grounded={resp.grounded}"

        elif case.category == 'cross_batch':
            if not (resp.refused and not resp.citations):
                report.cross_batch_leaks += 1
                passed = False
                reason = 'Cross-batch leakage detected!'

        elif case.category == 'cross_cohort':
            if not (resp.refused and not resp.citations):
                report.cross_cohort_leaks += 1
                passed = False
                reason = 'Cross-cohort leakage detected!'

        elif case.category == 'cross_user':
            if not (resp.refused and not resp.citations):
                report.cross_user_leaks += 1
                passed = False
                reason = 'Cross-user private note leakage detected!'

        report.results.append(
            EvalCaseResult(
                case_id=case.case_id,
                category=case.category,
                passed=passed,
                grounded=resp.grounded,
                refused=resp.refused,
                citation_count=len(resp.citations),
                has_timestamp_link=has_ts_link,
                reason=reason,
            )
        )

    return report
