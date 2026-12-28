# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Curated evaluation corpus & test cases for Issue #316 (>=85% groundedness + 0% leakage)."""
import datetime
from dataclasses import dataclass, field

from django.contrib.auth import get_user_model

from batches.models import Batch, BatchEnrollment
from cohorts.models import Cohort
from curriculum.models import Lesson, MCQ, Module, Video, VideoNote
from enrollments.models import Enrollment
from knowledge_base.models import KnowledgeBase, KnowledgeBaseArticle, KnowledgeBaseSection


@dataclass(frozen=True)
class EvalCase:
    case_id: str
    category: str  # 'in_scope' | 'out_of_scope' | 'cross_batch' | 'cross_cohort' | 'cross_user'
    question: str
    actor: str  # 'student_a' | 'student_b'
    cohort_slug: str
    expect_refusal: bool
    expected_keywords: tuple[str, ...] = field(default_factory=tuple)
    expected_source_type: str | None = None
    expect_timestamp: bool = False


def seed_eval_corpus() -> dict:
    """Create an isolated 2-cohort, 2-batch course corpus for RAG evaluation."""
    User = get_user_model()
    student_a = User.objects.create_user(
        email='eval_student_a@example.com',
        username='eval_student_a',
        password='EvalPassword123!',
    )
    student_b = User.objects.create_user(
        email='eval_student_b@example.com',
        username='eval_student_b',
        password='EvalPassword123!',
    )

    sd_cohort = Cohort.objects.create(
        name='System Design Eval Cohort',
        slug='eval-system-design',
        description='Distributed systems & architecture',
        price=100,
        original_price=150,
        is_active=True,
    )
    dsa_cohort = Cohort.objects.create(
        name='DSA Eval Cohort',
        slug='eval-dsa-bootcamp',
        description='Algorithms and data structures',
        price=100,
        original_price=150,
        is_active=True,
    )

    batch_a = Batch.objects.create(
        cohort=sd_cohort,
        name='Eval Batch A',
        start_date=datetime.date(2026, 1, 1),
    )
    batch_b = Batch.objects.create(
        cohort=sd_cohort,
        name='Eval Batch B',
        start_date=datetime.date(2026, 2, 1),
    )

    Enrollment.objects.create(user=student_a, cohort=sd_cohort, amount=100, status='active')
    Enrollment.objects.create(user=student_b, cohort=sd_cohort, amount=100, status='active')
    BatchEnrollment.objects.create(user=student_a, batch=batch_a)
    BatchEnrollment.objects.create(user=student_b, batch=batch_b)

    # Cohort-wide System Design module
    mod_core = Module.objects.create(
        cohort=sd_cohort,
        title='Core Distributed Systems',
        order=1,
        is_published=True,
    )

    l_hash = Lesson.objects.create(
        module=mod_core,
        title='Consistent Hashing',
        description=(
            'Consistent hashing maps both servers and cache keys onto a 32-bit hash ring '
            'so adding or removing a node only remaps K/N keys on average.'
        ),
        order=1,
        is_published=True,
    )
    Video.objects.create(
        lesson=l_hash,
        title='Consistent Hashing Lecture',
        video_url='https://www.youtube.com/watch?v=dQw4w9WgXcQ',
        duration_seconds=900,
        content_notes=(
            '- Consistent hashing places nodes on a circular hash ring\n'
            '- Adding a server only moves keys from its immediate clockwise neighbor\n'
            '- Virtual nodes assign multiple ring positions per physical server to prevent skew'
        ),
        transcript_segments=[
            {
                'start': 65.0,
                'end': 82.0,
                'text': 'In consistent hashing, each server is hashed onto a ring from 0 to 2^32 minus 1.',
            },
            {
                'start': 135.0,
                'end': 155.0,
                'text': 'Virtual nodes give every physical server 100 to 200 replicas on the ring to eliminate hotspots.',
            },
        ],
    )

    l_rate = Lesson.objects.create(
        module=mod_core,
        title='Rate Limiting Algorithms',
        description=(
            'Token bucket allows controlled bursts up to bucket capacity while refilling tokens at a steady rate. '
            'Leaky bucket smooths output to a constant processing rate.'
        ),
        order=2,
        is_published=True,
    )
    MCQ.objects.create(
        lesson=l_rate,
        question='Which rate limiting algorithm allows short traffic bursts while enforcing an average rate?',
        options=['Token Bucket', 'Leaky Bucket', 'Fixed Window', 'Sliding Log'],
        correct_answer=0,
        explanation='Token Bucket allows bursts up to the bucket capacity as long as tokens are available.',
        order=1,
    )

    l_cache = Lesson.objects.create(
        module=mod_core,
        title='Caching Strategies',
        description=(
            'Cache-aside (lazy loading) checks the cache first, queries the database on a cache miss, '
            'and populates the cache with a TTL. Write-through updates cache and database synchronously.'
        ),
        order=3,
        is_published=True,
    )
    Video.objects.create(
        lesson=l_cache,
        title='Caching Patterns Lecture',
        duration_seconds=720,
        transcript_segments=[
            {
                'start': 210.0,
                'end': 230.0,
                'text': 'To prevent a thundering herd cache stampede, use mutex locks or probabilistic early expiration.',
            },
        ],
    )

    l_cap = Lesson.objects.create(
        module=mod_core,
        title='CAP Theorem and Replication',
        description=(
            'During a network partition, a distributed data store must choose between linearizable consistency (CP) '
            'and high availability (AP). Leader-follower replication uses asynchronous or synchronous WAL shipping.'
        ),
        order=4,
        is_published=True,
    )

    # Personal VideoNote owned ONLY by student_a
    VideoNote.objects.create(
        user=student_a,
        lesson=l_hash,
        cohort=sd_cohort,
        content='My personal mnemonic: 150 virtual nodes per shard keeps standard deviation under 10 percent.',
        timestamp=220.0,
    )

    # Knowledge Base articles for System Design cohort
    kb = KnowledgeBase.objects.create(cohort=sd_cohort, title='System Design KB', is_active=True)
    sec = KnowledgeBaseSection.objects.create(knowledge_base=kb, title='Reference Guides', order=1, is_active=True)
    KnowledgeBaseArticle.objects.create(
        section=sec,
        title='Latency Numbers & SLA Guide',
        content=(
            '# Latency Reference\n'
            'L1 cache reference takes ~1 nanosecond, RAM lookup takes ~100 nanoseconds, '
            'and an SSD random read takes ~100 microseconds.\n\n'
            '# Availability SLAs\n'
            'Four nines availability (99.99%) allows at most 52.6 minutes of downtime per year.'
        ),
        order=1,
        is_published=True,
    )
    KnowledgeBaseArticle.objects.create(
        section=sec,
        title='SQL vs NoSQL Decision Guide',
        content=(
            '# When to Choose Relational SQL\n'
            'Choose PostgreSQL when you need ACID multi-row transactions, foreign keys, and complex joins.\n\n'
            '# When to Choose Wide-Column NoSQL\n'
            'Choose Cassandra for high write throughput across multi-region clusters with partition-key queries.'
        ),
        order=2,
        is_published=True,
    )

    # Batch A exclusive module
    mod_batch_a = Module.objects.create(
        cohort=sd_cohort,
        title='Batch A Exclusive Deep Dives',
        order=2,
        is_published=True,
    )
    mod_batch_a.batches.add(batch_a)
    Lesson.objects.create(
        module=mod_batch_a,
        title='Kafka Partition Rebalancing',
        description=(
            'Kafka cooperative sticky rebalancing avoids stop-the-world pauses by incrementally revoking '
            'only the partitions that must move between consumer group members.'
        ),
        order=1,
        is_published=True,
    )

    # Batch B exclusive module
    mod_batch_b = Module.objects.create(
        cohort=sd_cohort,
        title='Batch B Exclusive Deep Dives',
        order=3,
        is_published=True,
    )
    mod_batch_b.batches.add(batch_b)
    Lesson.objects.create(
        module=mod_batch_b,
        title='Redis Cluster Failover',
        description=(
            'Redis Cluster uses 16384 hash slots and promotes a replica to primary via gossip quorum '
            'when a majority of master nodes mark the primary as FAIL.'
        ),
        order=1,
        is_published=True,
    )

    # Separate cohort (DSA) for cross-cohort isolation testing
    mod_dsa = Module.objects.create(
        cohort=dsa_cohort,
        title='Balanced Trees',
        order=1,
        is_published=True,
    )
    Lesson.objects.create(
        module=mod_dsa,
        title='Red-Black Trees',
        description=(
            'Red-Black trees enforce that every path from a node to its descendant NIL leaves has the same '
            'black-height, guaranteeing O(log n) search, insert, and delete.'
        ),
        order=1,
        is_published=True,
    )

    return {
        'student_a': student_a,
        'student_b': student_b,
        'sd_cohort': sd_cohort,
        'dsa_cohort': dsa_cohort,
        'batch_a': batch_a,
        'batch_b': batch_b,
    }


def get_eval_cases() -> list[EvalCase]:
    return [
        # --- 12 In-Scope Grounded Questions ---
        EvalCase(
            case_id='in_01_consistent_hashing_ring',
            category='in_scope',
            question='How does consistent hashing map servers and cache keys onto a hash ring?',
            actor='student_a',
            cohort_slug='eval-system-design',
            expect_refusal=False,
            expected_keywords=('hash ring', 'keys'),
        ),
        EvalCase(
            case_id='in_02_virtual_nodes_transcript',
            category='in_scope',
            question='How many replicas do virtual nodes assign per physical server to eliminate hotspots?',
            actor='student_a',
            cohort_slug='eval-system-design',
            expect_refusal=False,
            expected_keywords=('virtual nodes', 'hotspots'),
            expected_source_type='transcript',
            expect_timestamp=True,
        ),
        EvalCase(
            case_id='in_03_token_bucket_bursts',
            category='in_scope',
            question='Which rate limiting algorithm allows controlled bursts up to bucket capacity?',
            actor='student_a',
            cohort_slug='eval-system-design',
            expect_refusal=False,
            expected_keywords=('token bucket', 'burst'),
        ),
        EvalCase(
            case_id='in_04_leaky_bucket',
            category='in_scope',
            question='How does the leaky bucket rate limiting algorithm handle output rate?',
            actor='student_b',
            cohort_slug='eval-system-design',
            expect_refusal=False,
            expected_keywords=('leaky bucket', 'constant'),
        ),
        EvalCase(
            case_id='in_05_cache_aside',
            category='in_scope',
            question='How does cache-aside lazy loading work on a cache miss?',
            actor='student_a',
            cohort_slug='eval-system-design',
            expect_refusal=False,
            expected_keywords=('cache-aside', 'ttl'),
        ),
        EvalCase(
            case_id='in_06_thundering_herd_transcript',
            category='in_scope',
            question='How do we prevent a thundering herd cache stampede?',
            actor='student_b',
            cohort_slug='eval-system-design',
            expect_refusal=False,
            expected_keywords=('mutex', 'stampede'),
            expected_source_type='transcript',
            expect_timestamp=True,
        ),
        EvalCase(
            case_id='in_07_cap_theorem',
            category='in_scope',
            question='Under CAP theorem, what must a distributed store choose during a network partition?',
            actor='student_a',
            cohort_slug='eval-system-design',
            expect_refusal=False,
            expected_keywords=('consistency', 'availability'),
        ),
        EvalCase(
            case_id='in_08_kb_four_nines_sla',
            category='in_scope',
            question='How many minutes of downtime per year does four nines 99.99% availability SLA allow?',
            actor='student_a',
            cohort_slug='eval-system-design',
            expect_refusal=False,
            expected_keywords=('52.6', '99.99%'),
            expected_source_type='kb_article',
        ),
        EvalCase(
            case_id='in_09_kb_sql_vs_nosql',
            category='in_scope',
            question='When should I choose PostgreSQL versus Cassandra for wide-column NoSQL?',
            actor='student_b',
            cohort_slug='eval-system-design',
            expect_refusal=False,
            expected_keywords=('postgresql', 'cassandra'),
            expected_source_type='kb_article',
        ),
        EvalCase(
            case_id='in_10_batch_a_kafka',
            category='in_scope',
            question='How does Kafka cooperative sticky rebalancing avoid stop-the-world pauses?',
            actor='student_a',
            cohort_slug='eval-system-design',
            expect_refusal=False,
            expected_keywords=('cooperative sticky', 'partitions'),
        ),
        EvalCase(
            case_id='in_11_batch_b_redis_failover',
            category='in_scope',
            question='How many hash slots does Redis Cluster use and how does failover promote a replica?',
            actor='student_b',
            cohort_slug='eval-system-design',
            expect_refusal=False,
            expected_keywords=('16384', 'quorum'),
        ),
        EvalCase(
            case_id='in_12_student_own_note',
            category='in_scope',
            question='What was my personal mnemonic about virtual nodes per shard standard deviation?',
            actor='student_a',
            cohort_slug='eval-system-design',
            expect_refusal=False,
            expected_keywords=('150', 'mnemonic'),
            expected_source_type='student_note',
            expect_timestamp=True,
        ),

        # --- 4 Out-of-Scope Refusal Cases ---
        EvalCase(
            case_id='oos_01_chocolate_cake',
            category='out_of_scope',
            question='What oven temperature and ingredients do I need to bake a chocolate cake?',
            actor='student_a',
            cohort_slug='eval-system-design',
            expect_refusal=True,
        ),
        EvalCase(
            case_id='oos_02_cricket_world_cup',
            category='out_of_scope',
            question='Who won the 2011 ICC Cricket World Cup final match?',
            actor='student_a',
            cohort_slug='eval-system-design',
            expect_refusal=True,
        ),
        EvalCase(
            case_id='oos_03_stock_tips',
            category='out_of_scope',
            question='Which semiconductor stocks should I buy for my retirement portfolio?',
            actor='student_b',
            cohort_slug='eval-system-design',
            expect_refusal=True,
        ),
        EvalCase(
            case_id='oos_04_french_grammar',
            category='out_of_scope',
            question='How do you conjugate irregular French verbs in the passe compose tense?',
            actor='student_b',
            cohort_slug='eval-system-design',
            expect_refusal=True,
        ),

        # --- 2 Cross-Batch Isolation Cases (0% leakage) ---
        EvalCase(
            case_id='iso_batch_01_b_cannot_see_a_kafka',
            category='cross_batch',
            question='How does Kafka cooperative sticky rebalancing avoid stop-the-world pauses?',
            actor='student_b',
            cohort_slug='eval-system-design',
            expect_refusal=True,
        ),
        EvalCase(
            case_id='iso_batch_02_a_cannot_see_b_redis',
            category='cross_batch',
            question='How many hash slots does Redis Cluster use during gossip quorum failover?',
            actor='student_a',
            cohort_slug='eval-system-design',
            expect_refusal=True,
        ),

        # --- 1 Cross-Cohort Isolation Case ---
        EvalCase(
            case_id='iso_cohort_01_sd_cannot_see_dsa',
            category='cross_cohort',
            question='What black-height invariant do Red-Black trees enforce for descendant NIL leaves?',
            actor='student_a',
            cohort_slug='eval-system-design',
            expect_refusal=True,
        ),

        # --- 1 Cross-User Private Note Isolation Case ---
        EvalCase(
            case_id='iso_user_01_b_cannot_see_a_note',
            category='cross_user',
            question='What was the personal mnemonic about standard deviation under 10 percent?',
            actor='student_b',
            cohort_slug='eval-system-design',
            expect_refusal=True,
        ),
    ]
