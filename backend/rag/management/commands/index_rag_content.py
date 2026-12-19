# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.core.management.base import BaseCommand, CommandError

from cohorts.models import Cohort
from rag.indexer import index_all_cohorts, index_cohort


class Command(BaseCommand):
    help = 'Chunk and embed lessons, transcripts, notes, and KB articles into the RAG pgvector index.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--cohort',
            type=str,
            default=None,
            help='Optional cohort slug to index. Omit to index all active cohorts.',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Re-embed all chunks even if their content hash has not changed.',
        )
        parser.add_argument(
            '--no-student-notes',
            action='store_true',
            help='Skip indexing per-student VideoNote entries.',
        )

    def handle(self, *args, **options):
        cohort_slug = options['cohort']
        force = options['force']
        include_student_notes = not options['no_student_notes']

        if cohort_slug:
            try:
                cohort = Cohort.objects.get(slug=cohort_slug)
            except Cohort.DoesNotExist as exc:
                raise CommandError(f"Cohort '{cohort_slug}' not found.") from exc
            stats = index_cohort(
                cohort,
                force=force,
                include_student_notes=include_student_notes,
            )
            scope = f"cohort '{cohort.slug}'"
        else:
            stats = index_all_cohorts(
                force=force,
                include_student_notes=include_student_notes,
            )
            scope = 'all active cohorts'

        self.stdout.write(
            self.style.SUCCESS(
                f"RAG indexing complete for {scope}: "
                f"created={stats.created}, updated={stats.updated}, "
                f"skipped={stats.skipped}, deleted={stats.deleted}"
            )
        )
