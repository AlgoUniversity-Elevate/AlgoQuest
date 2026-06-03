import datetime
from django.core.management.base import BaseCommand
from django.utils import timezone
from cohorts.models import Cohort
from curriculum.models import Module, Lesson, Video, Notes, MCQ, ContentEvent


LESSONS = [
    # (title, lesson_type, days_ago, has_video, has_notes, has_quiz)
    ("Python Basics & Setup",          "mixed", 45, True,  True,  False),
    ("Data Types and Variables",       "video", 40, True,  False, False),
    ("Control Flow & Loops",           "mixed", 35, True,  True,  True),
    ("Functions & Scope",              "video", 28, True,  False, False),
    ("OOP in Python",                  "mixed", 21, True,  True,  True),
    ("NumPy Fundamentals",             "notes", 17, False, True,  False),
    ("Pandas for Data Analysis",       "mixed", 14, True,  True,  False),
    ("Linear Algebra Review",          "notes",  10, False, True,  True),
    ("Probability & Statistics",       "mixed",   7, True,  True,  True),
    ("Intro to Machine Learning",      "video",   4, True,  False, False),
    ("Supervised Learning Algorithms", "mixed",   2, True,  True,  True),
    ("Model Evaluation & Metrics",     "video",   1, True,  False, True),
]

MODULE_2_LESSONS = [
    ("Deep Learning Intro",    "video",  0, True,  False, False),
    ("Neural Networks",        "mixed",  0, True,  True,  False),
]


class Command(BaseCommand):
    help = 'Seed curriculum data with modules, lessons, and calendar events for the AI Engineer cohort'

    def add_arguments(self, parser):
        parser.add_argument('--slug', default='ai-engineer', help='Cohort slug to seed curriculum for')

    def handle(self, *args, **options):
        slug = options['slug']
        try:
            cohort = Cohort.objects.get(slug=slug)
        except Cohort.DoesNotExist:
            self.stdout.write(self.style.ERROR(f'Cohort "{slug}" not found. Run seed_data first.'))
            return

        self.stdout.write(f'Seeding curriculum for: {cohort.name}')

        # Clear existing curriculum for this cohort to avoid duplicates
        Module.objects.filter(cohort=cohort).delete()
        ContentEvent.objects.filter(cohort=cohort).delete()

        # ── Module 1: Foundations ──
        mod1 = Module.objects.create(
            cohort=cohort,
            title='Foundations',
            description='Python, Math, and Data fundamentals every AI engineer needs.',
            order=1,
            is_published=True,
        )
        self.stdout.write(f'  Created module: {mod1.title}')

        for i, (title, ltype, days_ago, has_vid, has_notes, has_quiz) in enumerate(LESSONS, start=1):
            lesson = Lesson.objects.create(
                module=mod1,
                title=title,
                lesson_type=ltype,
                order=i,
                is_published=True,
            )

            event_date = (timezone.now() - datetime.timedelta(days=days_ago)).date()

            if has_vid:
                Video.objects.create(
                    lesson=lesson,
                    title=title,
                    video_url='https://www.youtube.com/watch?v=dQw4w9WgXcQ',
                    duration_seconds=600 + i * 120,
                    provider='other',
                )
                ContentEvent.objects.update_or_create(
                    lesson=lesson, event_type='video',
                    defaults={
                        'cohort': cohort,
                        'batch': None,
                        'title': f'New class: {title}',
                        'date': event_date,
                    }
                )

            if has_notes:
                Notes.objects.create(
                    lesson=lesson,
                    title=f'{title} — Notes',
                    file_url='https://example.com/notes.pdf',
                    file_type='pdf',
                    order=1,
                )
                ContentEvent.objects.update_or_create(
                    lesson=lesson, event_type='notes',
                    defaults={
                        'cohort': cohort,
                        'batch': None,
                        'title': f'New notes: {title}',
                        'date': event_date,
                    }
                )

            if has_quiz:
                MCQ.objects.create(
                    lesson=lesson,
                    question=f'Sample question for {title}?',
                    options=['Option A', 'Option B', 'Option C', 'Option D'],
                    correct_answer=0,
                    explanation='Option A is correct.',
                    order=1,
                )
                ContentEvent.objects.update_or_create(
                    lesson=lesson, event_type='quiz',
                    defaults={
                        'cohort': cohort,
                        'batch': None,
                        'title': f'New quiz: {title}',
                        'date': event_date,
                    }
                )

            self.stdout.write(f'    Lesson {i}: {title}')

        # ── Module 2: Deep Learning (preview of upcoming content) ──
        mod2 = Module.objects.create(
            cohort=cohort,
            title='Deep Learning',
            description='Neural networks, backpropagation, and modern architectures.',
            order=2,
            is_published=True,
        )
        self.stdout.write(f'  Created module: {mod2.title}')

        for i, (title, ltype, days_ago, has_vid, has_notes, has_quiz) in enumerate(MODULE_2_LESSONS, start=1):
            lesson = Lesson.objects.create(
                module=mod2,
                title=title,
                lesson_type=ltype,
                order=i,
                is_published=True,
            )
            event_date = timezone.now().date()
            if has_vid:
                Video.objects.create(
                    lesson=lesson,
                    title=title,
                    video_url='https://www.youtube.com/watch?v=dQw4w9WgXcQ',
                    duration_seconds=900,
                    provider='other',
                )
                ContentEvent.objects.update_or_create(
                    lesson=lesson, event_type='video',
                    defaults={
                        'cohort': cohort,
                        'batch': None,
                        'title': f'New class: {title}',
                        'date': event_date,
                    }
                )
            self.stdout.write(f'    Lesson {i}: {title}')

        total_events = ContentEvent.objects.filter(cohort=cohort).count()
        self.stdout.write(self.style.SUCCESS(
            f'\nDone! {Module.objects.filter(cohort=cohort).count()} modules, '
            f'{Lesson.objects.filter(module__cohort=cohort).count()} lessons, '
            f'{total_events} calendar events created.'
        ))
