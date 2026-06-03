import datetime
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Lesson, Video, Notes, MCQ, ContentEvent


def _cohort_and_batch(lesson):
    """Returns (cohort, batch_or_None) for a lesson."""
    module = lesson.module
    cohort = module.cohort
    # If the module is scoped to specific batches, use the first one as the event batch.
    # Students in any of the assigned batches will still see it — batch is used for filtering.
    batches = list(module.batches.all())
    batch = batches[0] if batches else None
    return cohort, batch


def _make_event(lesson, event_type, label_prefix):
    if not lesson.is_published:
        return
    cohort, batch = _cohort_and_batch(lesson)
    title = f"{label_prefix}: {lesson.title}"
    ContentEvent.objects.update_or_create(
        lesson=lesson,
        event_type=event_type,
        defaults={
            'cohort': cohort,
            'batch': batch,
            'title': title,
            'date': datetime.date.today(),
        },
    )


@receiver(post_save, sender=Lesson)
def lesson_published(sender, instance, **kwargs):
    """When a lesson is published, create events for all content types already attached."""
    if not instance.is_published:
        return
    if hasattr(instance, 'video'):
        _make_event(instance, 'video', 'New class')
    if instance.notes.exists():
        _make_event(instance, 'notes', 'New notes')
    if instance.mcqs.exists():
        _make_event(instance, 'quiz', 'New quiz')


@receiver(post_save, sender=Video)
def video_saved(sender, instance, **kwargs):
    _make_event(instance.lesson, 'video', 'New class')


@receiver(post_save, sender=Notes)
def notes_saved(sender, instance, **kwargs):
    _make_event(instance.lesson, 'notes', 'New notes')


@receiver(post_save, sender=MCQ)
def mcq_saved(sender, instance, **kwargs):
    _make_event(instance.lesson, 'quiz', 'New quiz')
