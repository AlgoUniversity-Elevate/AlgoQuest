from django.db import models


class LandingPageConfig(models.Model):
    """Singleton config for landing page - stores hero, countdown, stats, and guarantee settings."""

    # Hero Section
    hero_headline = models.TextField()
    hero_subheadline = models.TextField()
    hero_video_url = models.URLField(blank=True)
    hero_poster_url = models.URLField(blank=True)
    hero_cta_text = models.CharField(max_length=100)
    hero_cta_href = models.CharField(max_length=100)
    hero_urgency_text = models.CharField(max_length=200, blank=True)

    # Hero Stats (stored as JSON array)
    hero_stats = models.JSONField(default=list)  # [{"value": "27+", "label": "GSoC Selections"}, ...]

    # Countdown/Cohort Info
    enrollment_deadline = models.DateTimeField()
    seats_left = models.PositiveIntegerField(default=50)
    cohort_name = models.CharField(max_length=200, default="")  # e.g., "System Design Engineer Cohort"
    cohort_start_date = models.CharField(max_length=100)

    # Social Proof Stats
    total_enrolled = models.PositiveIntegerField(default=5000)
    completion_rate = models.PositiveIntegerField(default=94)  # percentage
    companies_hiring = models.PositiveIntegerField(default=50)
    average_rating = models.DecimalField(max_digits=2, decimal_places=1, default=4.9)

    # Guarantee
    guarantee_days = models.PositiveIntegerField(default=7)

    # Contact & Footer
    contact_email = models.EmailField(default='contact@algoelevate.ai')
    contact_phone = models.CharField(max_length=20, default='+91 8790191552')
    footer_tagline = models.CharField(
        max_length=200,
        default='5,000+ engineers trained. 85%+ placement rate.',
        help_text='Shown in footer bottom bar'
    )

    # Why Different Section
    why_different_video_url = models.URLField(
        blank=True,
        help_text='YouTube embed URL for the Why Different section'
    )
    why_different_video_thumbnail = models.URLField(
        blank=True,
        help_text='Video thumbnail image URL'
    )
    why_different_presenter_name = models.CharField(
        max_length=100,
        blank=True,
        help_text='Name of presenter shown below video'
    )
    why_different_presenter_title = models.CharField(
        max_length=200,
        blank=True,
        help_text='Title/credentials of presenter'
    )

    # Landing Page Content Selections (like per-cohort content)
    transformations = models.ManyToManyField(
        'Transformation',
        blank=True,
        related_name='landing_configs',
        help_text='Select transformations for the "Where You\'ll Be" section'
    )
    why_different_cards = models.ManyToManyField(
        'WhyDifferentCard',
        blank=True,
        related_name='landing_configs',
        help_text='Select cards for the "Why Engineers Choose Us" section'
    )

    # Meta
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'landing_page_config'
        verbose_name = 'Landing Page Configuration'
        verbose_name_plural = 'Landing Page Configurations'

    def __str__(self):
        return f"Landing Page Config ({self.cohort_name})"

    @classmethod
    def get_active(cls):
        """Get the active landing page configuration."""
        return cls.objects.filter(is_active=True).first()


class CompanyLogo(models.Model):
    """Company logos for the logo marquee section."""
    name = models.CharField(max_length=100)
    logo_url = models.URLField()
    website_url = models.URLField(blank=True)
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'company_logos'
        ordering = ['display_order', 'name']
        verbose_name = 'Company Logo'
        verbose_name_plural = 'Company Logos'

    def __str__(self):
        return self.name


class Instructor(models.Model):
    """Instructor/Mentor profiles."""
    name = models.CharField(max_length=100)
    role = models.CharField(max_length=100)
    bio = models.TextField()
    image_url = models.URLField()
    # Achievement badges: [{"icon": "Star", "text": "6★ on CodeChef"}, ...]
    achievement_badges = models.JSONField(default=list)
    # Experience logos: [{"name": "Google", "url": "https://..."}, ...]
    experience_logos = models.JSONField(default=list)
    linkedin_url = models.URLField(blank=True)
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'instructors'
        ordering = ['display_order', 'name']
        verbose_name = 'Instructor'
        verbose_name_plural = 'Instructors'

    def __str__(self):
        return f"{self.name} - {self.role}"


class Testimonial(models.Model):
    """Student testimonials with optional salary transformation data."""

    CATEGORY_CHOICES = [
        ('fresher', 'Fresher'),
        ('experienced', 'Experienced'),
        ('career-switch', 'Career Switch'),
    ]

    TYPE_CHOICES = [
        ('text', 'Text'),
        ('salary', 'Salary Transformation'),
        ('video', 'Video'),
    ]

    name = models.CharField(max_length=100)
    role = models.CharField(max_length=100)
    company = models.CharField(max_length=100)
    previous_role = models.CharField(max_length=100, blank=True)
    image_url = models.URLField(blank=True)
    content = models.TextField()
    rating = models.PositiveIntegerField(default=5)

    # Salary transformation fields
    salary_before = models.CharField(max_length=50, blank=True)  # "0" or "4 LPA"
    salary_after = models.CharField(max_length=50, blank=True)   # "45 LPA"

    # Categorization
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='experienced')
    testimonial_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='text')
    is_featured = models.BooleanField(default=False)
    video_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)

    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'testimonials'
        ordering = ['display_order', '-is_featured']
        verbose_name = 'Testimonial'
        verbose_name_plural = 'Testimonials'

    def __str__(self):
        return f"{self.name} - {self.company}"


class SalaryReveal(models.Model):
    """Salary transformation showcase cards."""
    name = models.CharField(max_length=100)
    image_url = models.URLField()
    previous_company = models.CharField(max_length=100)
    current_company = models.CharField(max_length=100)
    salary_before = models.CharField(max_length=50)  # "0" or "4 LPA"
    salary_after = models.CharField(max_length=50)   # "45 LPA"
    percent_increase = models.PositiveIntegerField(default=0)
    timeline = models.CharField(max_length=100)  # "6 months"
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'salary_reveals'
        ordering = ['display_order']
        verbose_name = 'Salary Reveal'
        verbose_name_plural = 'Salary Reveals'

    def __str__(self):
        return f"{self.name}: {self.salary_before} -> {self.salary_after}"


class Bonus(models.Model):
    """Bonus items included with enrollment."""
    title = models.CharField(max_length=100)
    description = models.TextField()
    value = models.CharField(max_length=50)  # "15,000" (formatted value)
    features = models.JSONField(default=list)  # ["200+ problems", "Video solutions", ...]
    icon_name = models.CharField(max_length=50, default='Gift')  # Lucide icon name
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'bonuses'
        ordering = ['display_order']
        verbose_name = 'Bonus'
        verbose_name_plural = 'Bonuses'

    def __str__(self):
        return self.title


class FAQ(models.Model):
    """Frequently asked questions."""

    class Category(models.TextChoices):
        PROGRAM = 'Program', 'Program'
        PAYMENTS = 'Payments', 'Payments'
        SUPPORT = 'Support', 'Support'
        CAREER = 'Career', 'Career'

    question = models.TextField()
    answer = models.TextField()
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.PROGRAM,
    )
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'faqs'
        ordering = ['display_order']
        verbose_name = 'FAQ'
        verbose_name_plural = 'FAQs'

    def __str__(self):
        return self.question[:50] + '...' if len(self.question) > 50 else self.question


class PainPoint(models.Model):
    """Pain points for problem/agitation sections."""
    ICON_CHOICES = [
        ('Frown', 'Frown'),
        ('XCircle', 'X Circle'),
        ('RefreshCw', 'Refresh'),
        ('Compass', 'Compass'),
        ('AlertCircle', 'Alert Circle'),
        ('Clock', 'Clock'),
        ('TrendingDown', 'Trending Down'),
    ]

    icon_name = models.CharField(max_length=50, choices=ICON_CHOICES, default='Frown')
    title = models.CharField(max_length=100)
    description = models.TextField()
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'pain_points'
        ordering = ['display_order']
        verbose_name = 'Pain Point'
        verbose_name_plural = 'Pain Points'

    def __str__(self):
        return self.title


class Transformation(models.Model):
    """Before/after transformation items."""
    before = models.CharField(max_length=200)
    after = models.CharField(max_length=200)
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'transformations'
        ordering = ['display_order']
        verbose_name = 'Transformation'
        verbose_name_plural = 'Transformations'

    def __str__(self):
        return f"{self.before} → {self.after}"


class Achievement(models.Model):
    """Success story / achievement showcase (e.g., NeurIPS win)."""
    badge_text = models.CharField(
        max_length=50,
        help_text='Short badge text, e.g., "GLOBAL RANK #1"'
    )
    title = models.CharField(
        max_length=200,
        help_text='Main headline, e.g., "History Made at NeurIPS."'
    )
    subtitle = models.CharField(
        max_length=300,
        help_text='Secondary headline, e.g., "The first Indian team to win..."'
    )
    description = models.TextField(
        help_text='Longer description text'
    )
    # Highlights: [{"icon": "Trophy", "text": "1st Indian Team"}, ...]
    highlights = models.JSONField(
        default=list,
        help_text='Array of highlight items with icon and text'
    )
    video_url = models.URLField(
        blank=True,
        help_text='YouTube video URL (embed format)'
    )
    video_thumbnail = models.URLField(
        blank=True,
        help_text='Video thumbnail image URL'
    )
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'achievements'
        ordering = ['display_order']
        verbose_name = 'Achievement'
        verbose_name_plural = 'Achievements'

    def __str__(self):
        return self.title


class MentorInsight(models.Model):
    """Mentor insight videos for the 'Top 1% Engineers Mindset' section."""
    CATEGORY_CHOICES = [
        ('Leadership', 'Leadership'),
        ('Career Strategy', 'Career Strategy'),
        ('Industry Vision', 'Industry Vision'),
        ('Market Trends', 'Market Trends'),
        ('Tech Evolution', 'Tech Evolution'),
        ('Engineering', 'Engineering'),
        ('AI/ML', 'AI/ML'),
    ]

    title = models.CharField(max_length=100, help_text='e.g., "The Engineering Mindset"')
    category = models.CharField(
        max_length=50,
        choices=CATEGORY_CHOICES,
        default='Leadership',
        help_text='Category badge shown on card'
    )
    description = models.TextField(
        help_text='Short description shown on card'
    )
    video_url = models.URLField(
        help_text='YouTube URL (regular or Shorts)'
    )
    thumbnail_url = models.URLField(
        help_text='Thumbnail image URL for the card'
    )
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'mentor_insights'
        ordering = ['display_order']
        verbose_name = 'Mentor Insight'
        verbose_name_plural = 'Mentor Insights'

    def __str__(self):
        return f"{self.title} ({self.category})"


class WhyDifferentCard(models.Model):
    """Cards for the 'Why Elevate is Different' section."""
    ICON_CHOICES = [
        ('Rocket', 'Rocket'),
        ('Zap', 'Zap'),
        ('Package', 'Package'),
        ('Briefcase', 'Briefcase'),
        ('Users', 'Users'),
        ('Target', 'Target'),
        ('Award', 'Award'),
        ('TrendingUp', 'TrendingUp'),
        ('Code', 'Code'),
        ('Brain', 'Brain'),
    ]

    icon_name = models.CharField(max_length=50, choices=ICON_CHOICES, default='Rocket')
    title = models.CharField(max_length=100)
    description = models.TextField()
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'why_different_cards'
        ordering = ['display_order']
        verbose_name = 'Why Different Card'
        verbose_name_plural = 'Why Different Cards'

    def __str__(self):
        return self.title
