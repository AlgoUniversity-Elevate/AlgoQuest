# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.db import models


class Cohort(models.Model):
    """Cohort/Course model."""
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    long_description = models.TextField(blank=True)
    icon = models.CharField(max_length=100, blank=True)
    color = models.CharField(max_length=100)  # Tailwind gradient classes
    image = models.URLField()
    hero_video_url = models.URLField(
        blank=True,
        help_text='Optional: MP4 video URL for hero background. If provided, video plays instead of image.'
    )
    duration = models.CharField(max_length=50)
    level = models.CharField(max_length=20)  # Beginner/Intermediate/Advanced
    enrolled_count = models.PositiveIntegerField(default=0)
    start_date = models.CharField(max_length=50)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    original_price = models.DecimalField(max_digits=10, decimal_places=2)
    features = models.JSONField(default=list)
    curriculum = models.JSONField(default=list)

    # Per-cohort content (ManyToMany - select from existing content)
    mentors = models.ManyToManyField(
        'content.Instructor',
        blank=True,
        related_name='cohorts',
        help_text='Select mentors/instructors for this cohort'
    )
    testimonials = models.ManyToManyField(
        'content.Testimonial',
        blank=True,
        related_name='cohorts',
        help_text='Select testimonials to show on this cohort page'
    )
    faqs = models.ManyToManyField(
        'content.FAQ',
        blank=True,
        related_name='cohorts',
        help_text='Select FAQs for this cohort'
    )
    pain_points = models.ManyToManyField(
        'content.PainPoint',
        blank=True,
        related_name='cohorts',
        help_text='Select pain points for the problem section'
    )
    transformations = models.ManyToManyField(
        'content.Transformation',
        blank=True,
        related_name='cohorts',
        help_text='Select transformations for the before/after section'
    )
    achievements = models.ManyToManyField(
        'content.Achievement',
        blank=True,
        related_name='cohorts',
        help_text='Select achievements/success stories to showcase'
    )
    why_different_cards = models.ManyToManyField(
        'content.WhyDifferentCard',
        blank=True,
        related_name='cohorts',
        help_text='Select "Why Different" cards for this cohort'
    )
    # Why Different video config (per-cohort)
    why_different_video_url = models.URLField(
        blank=True,
        help_text='YouTube embed URL for the Why Different section video'
    )
    why_different_video_thumbnail = models.URLField(
        blank=True,
        help_text='Video thumbnail image URL'
    )
    why_different_presenter_name = models.CharField(
        max_length=100,
        blank=True,
        help_text='Presenter name shown below video'
    )
    why_different_presenter_title = models.CharField(
        max_length=200,
        blank=True,
        help_text='Presenter title/credentials'
    )

    # Program Overview / "Everything You Need" section
    program_overview_video_url = models.URLField(
        blank=True,
        help_text='YouTube URL for curriculum walkthrough video'
    )
    program_overview_video_title = models.CharField(
        max_length=200,
        blank=True,
        help_text='Video title, e.g., "Complete 10-Week Curriculum Walkthrough"'
    )
    program_overview_video_subtitle = models.CharField(
        max_length=300,
        blank=True,
        help_text='Video subtitle, e.g., "Learn what you\'ll master in the program"'
    )

    # Mentor Insights section
    mentor_insights = models.ManyToManyField(
        'content.MentorInsight',
        blank=True,
        related_name='cohorts',
        help_text='Select mentor insight videos for this cohort'
    )
    mentor_insights_headline = models.CharField(
        max_length=200,
        blank=True,
        default='',
        help_text='Section headline, e.g., "Learn the Mindset of Top 1% Engineers"'
    )
    mentor_insights_subtitle = models.CharField(
        max_length=300,
        blank=True,
        help_text='Subtitle with mentor credentials, e.g., "from Manohar Paluri, VP of AI @ Meta"'
    )

    # Refund policy (self-serve refund requests, see enrollments.refunds)
    refund_window_days = models.PositiveIntegerField(
        default=7,
        help_text='Days after enrollment during which a refund can be requested. 0 disables refunds.'
    )
    refund_max_progress_percent = models.PositiveIntegerField(
        default=10,
        help_text='Refunds are only allowed while course progress is below this percent.'
    )

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'cohorts'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class PricingPlan(models.Model):
    """Pricing plan model - each cohort has its own set of pricing plans."""
    cohort = models.ForeignKey(
        'Cohort',
        on_delete=models.CASCADE,
        related_name='pricing_plans'
    )
    plan_id = models.CharField(max_length=50)  # upfront, monthly, trial (unique per cohort)
    name = models.CharField(max_length=100)
    badge = models.CharField(max_length=50, blank=True)
    original_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    price_per_month = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    gst_rate = models.DecimalField(max_digits=4, decimal_places=2, default=0.18)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.CharField(max_length=255)
    highlight = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'pricing_plans'
        ordering = ['display_order']
        unique_together = ['cohort', 'plan_id']

    def __str__(self):
        return f"{self.cohort.name} - {self.name}"
