# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import datetime
import json
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APITestCase

from ai_gateway.exceptions import AllKeysExhaustedError
from batches.models import Batch, BatchEnrollment
from cohorts.models import Cohort
from curriculum.models import Lesson, Module, Video, VideoNote
from curriculum.transcripts import (
    _json3_to_segments,
    _vtt_to_segments,
    format_timestamp,
    parse_timestamped_transcript,
)
from enrollments.models import Enrollment
from knowledge_base.models import KnowledgeBase, KnowledgeBaseArticle, KnowledgeBaseSection
from rag.assistant import answer_question
from rag.chunking import chunk_markdown, chunk_text, chunk_transcript_segments
from rag.eval.runner import evaluate_rag
from rag.indexer import index_cohort, index_lesson
from rag.models import KnowledgeChunk
from rag.retriever import retrieve_chunks


class TranscriptSegmentTests(TestCase):
    def test_vtt_preserves_start_and_end_timestamps(self):
        vtt = (
            "WEBVTT\n\n"
            "00:01:05.000 --> 00:01:12.500\n"
            "Consistent hashing maps keys onto a ring.\n\n"
            "00:02:15.000 --> 00:02:22.000\n"
            "Virtual nodes balance load across shards.\n"
        )
        segs = _vtt_to_segments(vtt)
        self.assertEqual(len(segs), 2)
        self.assertEqual(segs[0]['start'], 65.0)
        self.assertEqual(segs[0]['end'], 72.5)
        self.assertEqual(segs[1]['start'], 135.0)
        self.assertEqual(format_timestamp(135.0), '02:15')
        self.assertEqual(format_timestamp(3665.0), '1:01:05')

    def test_json3_preserves_timestamps(self):
        raw = json.dumps({
            'events': [
                {'tStartMs': 65000, 'dDurationMs': 5000, 'segs': [{'utf8': 'Hello '}, {'utf8': 'world'}]},
                {'tStartMs': 135000, 'dDurationMs': 4000, 'segs': [{'utf8': 'Virtual nodes'}]},
            ]
        })
        segs = _json3_to_segments(raw)
        self.assertEqual(len(segs), 2)
        self.assertEqual(segs[0]['start'], 65.0)
        self.assertEqual(segs[0]['end'], 70.0)
        self.assertEqual(segs[1]['start'], 135.0)

    def test_parse_inline_timestamped_transcript(self):
        text = "[01:05] First concept explained.\n[02:15] Second concept explained."
        segs = parse_timestamped_transcript(text)
        self.assertEqual(len(segs), 2)
        self.assertEqual(segs[0]['start'], 65.0)
        self.assertEqual(segs[1]['start'], 135.0)


class ChunkingTests(TestCase):
    def test_chunk_text_splits_with_overlap(self):
        para = "Distributed consensus ensures replicas agree on state. " * 30
        chunks = chunk_text(para, max_chars=250, overlap_chars=60)
        self.assertGreater(len(chunks), 2)
        self.assertTrue(all(len(c) <= 300 for c in chunks))

    def test_chunk_markdown_keeps_headings(self):
        md = "# Intro\nOverview text.\n\n## Sharding\nHash partitioning details."
        drafts = chunk_markdown(md, base_title='Guide')
        self.assertEqual(len(drafts), 2)
        self.assertIn('Intro', drafts[0].title)
        self.assertIn('Sharding', drafts[1].title)

    def test_chunk_transcript_segments_keeps_time_bounds(self):
        segments = [
            {'start': 10.0, 'end': 20.0, 'text': 'Segment one about hash rings. ' * 10},
            {'start': 20.0, 'end': 35.0, 'text': 'Segment two about virtual nodes. ' * 10},
            {'start': 35.0, 'end': 50.0, 'text': 'Segment three about shard rebalancing. ' * 10},
        ]
        drafts = chunk_transcript_segments(segments, base_title='Lesson 1', max_chars=400, overlap_segments=1)
        self.assertGreaterEqual(len(drafts), 2)
        self.assertEqual(drafts[0].start_seconds, 10.0)
        self.assertIsNotNone(drafts[-1].end_seconds)


class IndexingAndScopingTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user_a = User.objects.create_user(email='a@test.com', username='user_a', password='Password123!')
        self.user_b = User.objects.create_user(email='b@test.com', username='user_b', password='Password123!')
        self.cohort = Cohort.objects.create(
            name='System Design', slug='sys-design', description='SD', price=100, original_price=150, is_active=True
        )
        self.batch_a = Batch.objects.create(cohort=self.cohort, name='Batch A', start_date=datetime.date(2026, 1, 1))
        self.batch_b = Batch.objects.create(cohort=self.cohort, name='Batch B', start_date=datetime.date(2026, 2, 1))

        self.mod_a = Module.objects.create(cohort=self.cohort, title='Batch A Mod', order=1, is_published=True)
        self.mod_a.batches.add(self.batch_a)
        self.lesson_a = Lesson.objects.create(
            module=self.mod_a,
            title='Kafka Rebalancing',
            description='Cooperative sticky rebalancing avoids stop-the-world consumer pauses.',
            order=1,
            is_published=True,
        )
        Video.objects.create(
            lesson=self.lesson_a,
            title='Kafka Video',
            duration_seconds=300,
            transcript_segments=[
                {'start': 90.0, 'end': 105.0, 'text': 'Incremental cooperative rebalancing moves minimal partitions.'},
            ],
        )
        VideoNote.objects.create(
            user=self.user_a,
            lesson=self.lesson_a,
            cohort=self.cohort,
            content='Personal note: cooperative sticky assignor prevents downtime.',
            timestamp=95.0,
        )

    def test_idempotent_indexing_and_unpublish_cleanup(self):
        s1 = index_cohort(self.cohort)
        self.assertEqual(s1.created, 3)
        self.assertEqual(s1.skipped, 0)

        s2 = index_cohort(self.cohort)
        self.assertEqual(s2.created, 0)
        self.assertEqual(s2.skipped, 3)

        # Unpublishing the lesson removes its indexed chunks cleanly
        self.lesson_a.is_published = False
        self.lesson_a.save(update_fields=['is_published'])
        s3 = index_lesson(self.lesson_a)
        self.assertGreaterEqual(s3.deleted, 2)
        self.assertFalse(KnowledgeChunk.objects.filter(source_type='lesson', source_id=self.lesson_a.id).exists())

    def test_cross_batch_and_cross_user_isolation(self):
        index_cohort(self.cohort)
        hits_a = retrieve_chunks(
            'How does Kafka cooperative sticky rebalancing work?',
            cohort=self.cohort,
            user=self.user_a,
            batch=self.batch_a,
        )
        self.assertGreater(len(hits_a), 0)

        hits_b = retrieve_chunks(
            'How does Kafka cooperative sticky rebalancing work?',
            cohort=self.cohort,
            user=self.user_b,
            batch=self.batch_b,
        )
        self.assertEqual(len(hits_b), 0)


class RagApiTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.student_a = User.objects.create_user(email='sa@test.com', username='sa', password='Password123!')
        self.student_b = User.objects.create_user(email='sb@test.com', username='sb', password='Password123!')
        self.outsider = User.objects.create_user(email='out@test.com', username='out', password='Password123!')

        self.cohort = Cohort.objects.create(
            name='System Design', slug='system-design', description='SD', price=100, original_price=150, is_active=True
        )
        self.batch_a = Batch.objects.create(cohort=self.cohort, name='Batch A', start_date=datetime.date(2026, 1, 1))
        self.batch_b = Batch.objects.create(cohort=self.cohort, name='Batch B', start_date=datetime.date(2026, 2, 1))

        Enrollment.objects.create(user=self.student_a, cohort=self.cohort, amount=100, status='active')
        Enrollment.objects.create(user=self.student_b, cohort=self.cohort, amount=100, status='active')
        BatchEnrollment.objects.create(user=self.student_a, batch=self.batch_a)
        BatchEnrollment.objects.create(user=self.student_b, batch=self.batch_b)

        mod = Module.objects.create(cohort=self.cohort, title='Core', order=1, is_published=True)
        mod.batches.add(self.batch_a)
        self.lesson = Lesson.objects.create(
            module=mod,
            title='Consistent Hashing',
            description='Hash rings minimize key remapping when servers join.',
            order=1,
            is_published=True,
        )
        Video.objects.create(
            lesson=self.lesson,
            title='Consistent Hashing Video',
            video_url='https://www.youtube.com/watch?v=dQw4w9WgXcQ',
            duration_seconds=600,
            transcript_segments=[
                {'start': 135.0, 'end': 150.0, 'text': 'Virtual nodes prevent hotspots across consistent hashing shards.'},
            ],
        )
        index_cohort(self.cohort)

    def test_requires_authentication(self):
        resp = self.client.post('/api/rag/system-design/ask', {'question': 'What is consistent hashing?'}, format='json')
        self.assertEqual(resp.status_code, 401)

    def test_requires_enrollment(self):
        self.client.force_authenticate(user=self.outsider)
        resp = self.client.post('/api/rag/system-design/ask', {'question': 'What is consistent hashing?'}, format='json')
        self.assertEqual(resp.status_code, 403)

    def test_rejects_empty_question(self):
        self.client.force_authenticate(user=self.student_a)
        resp = self.client.post('/api/rag/system-design/ask', {'question': '   '}, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_blocks_cross_batch_lesson_id_probe(self):
        self.client.force_authenticate(user=self.student_b)
        resp = self.client.post(
            '/api/rag/system-design/ask',
            {'question': 'What are virtual nodes?', 'lesson_id': self.lesson.id},
            format='json',
        )
        self.assertEqual(resp.status_code, 403)

    def test_grounded_answer_returns_citations_and_timestamp_links(self):
        self.client.force_authenticate(user=self.student_a)
        with patch(
            'rag.assistant.generate_completion',
            return_value='Virtual nodes prevent hotspots across shards at 02:15 [1].',
        ):
            resp = self.client.post(
                '/api/rag/system-design/ask',
                {'question': 'How do virtual nodes prevent hotspots in consistent hashing?'},
                format='json',
            )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.data['grounded'])
        self.assertFalse(resp.data['refused'])
        self.assertGreaterEqual(len(resp.data['citations']), 1)
        cit = resp.data['citations'][0]
        self.assertEqual(cit['timestamp_display'], '02:15')
        self.assertIn(f'lesson={self.lesson.id}&t=135', cit['url'])
        self.assertIn('t=135s', cit['video_timestamp_url'])

    def test_refuses_when_llm_omits_citations(self):
        self.client.force_authenticate(user=self.student_a)
        with patch(
            'rag.assistant.generate_completion',
            return_value='Virtual nodes are great for load balancing.',
        ):
            resp = self.client.post(
                '/api/rag/system-design/ask',
                {'question': 'How do virtual nodes prevent hotspots?'},
                format='json',
            )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(resp.data['grounded'])
        self.assertTrue(resp.data['refused'])
        self.assertEqual(resp.data['refusal_reason'], 'missing_citations')

    def test_returns_503_on_ai_gateway_failure(self):
        self.client.force_authenticate(user=self.student_a)
        with patch('rag.assistant.generate_completion', side_effect=AllKeysExhaustedError('down')):
            resp = self.client.post(
                '/api/rag/system-design/ask',
                {'question': 'How do virtual nodes prevent hotspots?'},
                format='json',
            )
        self.assertEqual(resp.status_code, 503)


class RagEvalHarnessTests(TestCase):
    def test_eval_set_meets_85_percent_grounded_and_zero_leakage(self):
        report = evaluate_rag(use_live_llm=False)
        self.assertGreaterEqual(
            report.in_scope_grounded_rate,
            0.85,
            f"Grounded rate {report.in_scope_grounded_rate:.2%} < 85%",
        )
        self.assertEqual(report.out_of_scope_refusal_rate, 1.0)
        self.assertEqual(report.cross_batch_leaks, 0)
        self.assertEqual(report.cross_cohort_leaks, 0)
        self.assertEqual(report.cross_user_leaks, 0)
