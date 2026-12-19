# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from rag.eval.runner import evaluate_rag


class Command(BaseCommand):
    help = 'Run the RAG Lesson Assistant groundedness & isolation evaluation suite (Issue #316).'

    def add_arguments(self, parser):
        parser.add_argument(
            '--live',
            action='store_true',
            help='Call the live configured LLM (Groq/NIM) instead of the deterministic offline synthesizer.',
        )
        parser.add_argument(
            '--min-grounded',
            type=float,
            default=0.85,
            help='Minimum required grounded answer rate (default: 0.85).',
        )

    def handle(self, *args, **options):
        use_live = options['live']
        min_grounded = options['min_grounded']

        # Wrap in an atomic rollback block so the eval corpus never pollutes the DB
        class _RollbackAfterEval(Exception):
            pass

        report = None
        try:
            with transaction.atomic():
                report = evaluate_rag(use_live_llm=use_live)
                raise _RollbackAfterEval()
        except _RollbackAfterEval:
            pass

        for item in report.results:
            status_tag = 'PASS' if item.passed else 'FAIL'
            self.stdout.write(
                f"[{status_tag}] {item.case_id} ({item.category}) "
                f"grounded={item.grounded} refused={item.refused} "
                f"citations={item.citation_count} ts_link={item.has_timestamp_link}"
                + (f" — {item.reason}" if not item.passed else '')
            )

        self.stdout.write('')
        self.stdout.write(
            f"In-scope grounded rate : {report.in_scope_grounded}/{report.in_scope_total} "
            f"({report.in_scope_grounded_rate * 100:.1f}%)"
        )
        self.stdout.write(
            f"Out-of-scope refusal   : {report.out_of_scope_refused}/{report.out_of_scope_total} "
            f"({report.out_of_scope_refusal_rate * 100:.1f}%)"
        )
        self.stdout.write(
            f"Isolation leaks        : cross_batch={report.cross_batch_leaks}, "
            f"cross_cohort={report.cross_cohort_leaks}, cross_user={report.cross_user_leaks}"
        )

        if report.in_scope_grounded_rate < min_grounded:
            raise CommandError(
                f"Grounded rate {report.in_scope_grounded_rate:.2%} is below threshold {min_grounded:.2%}."
            )
        if report.total_leaks > 0:
            raise CommandError(f"Isolation leakage detected ({report.total_leaks} leaks).")

        self.stdout.write(self.style.SUCCESS('RAG evaluation passed all acceptance criteria!'))
