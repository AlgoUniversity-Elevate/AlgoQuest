from django.contrib import admin
from import_export import resources
from import_export.admin import ImportExportModelAdmin
from .models import (
    LandingPageConfig,
    CompanyLogo,
    Instructor,
    Testimonial,
    SalaryReveal,
    Bonus,
    FAQ,
    PainPoint,
    Transformation,
    Achievement,
    WhyDifferentCard,
    MentorInsight,
)


# Resource classes for import/export
class CompanyLogoResource(resources.ModelResource):
    class Meta:
        model = CompanyLogo
        fields = ('id', 'name', 'logo_url', 'website_url', 'display_order', 'is_active')
        export_order = fields


class InstructorResource(resources.ModelResource):
    class Meta:
        model = Instructor
        fields = ('id', 'name', 'role', 'bio', 'image_url', 'linkedin_url', 'display_order', 'is_active')
        export_order = fields


class TestimonialResource(resources.ModelResource):
    class Meta:
        model = Testimonial
        fields = ('id', 'name', 'role', 'company', 'previous_role', 'image_url', 'content',
                  'rating', 'salary_before', 'salary_after', 'category', 'testimonial_type',
                  'is_featured', 'video_url', 'linkedin_url', 'display_order', 'is_active')
        export_order = fields


class SalaryRevealResource(resources.ModelResource):
    class Meta:
        model = SalaryReveal
        fields = ('id', 'name', 'image_url', 'previous_company', 'current_company',
                  'salary_before', 'salary_after', 'percent_increase', 'timeline',
                  'display_order', 'is_active')
        export_order = fields


class BonusResource(resources.ModelResource):
    class Meta:
        model = Bonus
        fields = ('id', 'title', 'description', 'value', 'icon_name', 'display_order', 'is_active')
        export_order = fields


class FAQResource(resources.ModelResource):
    class Meta:
        model = FAQ
        fields = ('id', 'question', 'answer', 'display_order', 'is_active')
        export_order = fields


class PainPointResource(resources.ModelResource):
    class Meta:
        model = PainPoint
        fields = ('id', 'icon_name', 'title', 'description', 'display_order', 'is_active')
        export_order = fields


class TransformationResource(resources.ModelResource):
    class Meta:
        model = Transformation
        fields = ('id', 'before', 'after', 'display_order', 'is_active')
        export_order = fields


class AchievementResource(resources.ModelResource):
    class Meta:
        model = Achievement
        fields = ('id', 'badge_text', 'title', 'subtitle', 'description',
                  'video_url', 'video_thumbnail', 'display_order', 'is_active')
        export_order = fields


class WhyDifferentCardResource(resources.ModelResource):
    class Meta:
        model = WhyDifferentCard
        fields = ('id', 'icon_name', 'title', 'description', 'display_order', 'is_active')
        export_order = fields


class MentorInsightResource(resources.ModelResource):
    class Meta:
        model = MentorInsight
        fields = ('id', 'title', 'category', 'description', 'video_url', 'thumbnail_url',
                  'display_order', 'is_active')
        export_order = fields


# Admin classes
@admin.register(LandingPageConfig)
class LandingPageConfigAdmin(admin.ModelAdmin):
    list_display = ['cohort_name', 'cohort_start_date', 'is_active', 'updated_at']
    list_filter = ['is_active']
    readonly_fields = ['created_at', 'updated_at']
    filter_horizontal = ['transformations', 'why_different_cards']

    fieldsets = (
        ('Hero Section', {
            'fields': (
                'hero_headline', 'hero_subheadline', 'hero_video_url',
                'hero_poster_url', 'hero_cta_text', 'hero_cta_href',
                'hero_urgency_text', 'hero_stats'
            )
        }),
        ('Countdown/Cohort Info', {
            'fields': (
                'enrollment_deadline', 'seats_left',
                'cohort_name', 'cohort_start_date'
            )
        }),
        ('Social Proof Stats', {
            'fields': (
                'total_enrolled', 'completion_rate',
                'companies_hiring', 'average_rating'
            )
        }),
        ('Guarantee', {
            'fields': ('guarantee_days',)
        }),
        ('Contact & Footer', {
            'fields': ('contact_email', 'contact_phone', 'footer_tagline')
        }),
        ('Why Different Section', {
            'fields': (
                'why_different_video_url', 'why_different_video_thumbnail',
                'why_different_presenter_name', 'why_different_presenter_title'
            ),
            'description': 'Video and presenter info for the "Why Elevate is Different" section'
        }),
        ('Landing Page Content', {
            'fields': ('transformations', 'why_different_cards'),
            'description': 'Select which items to display on the home page (like per-cohort content)'
        }),
        ('Status', {
            'fields': ('is_active', 'created_at', 'updated_at')
        }),
    )


@admin.register(CompanyLogo)
class CompanyLogoAdmin(ImportExportModelAdmin):
    resource_class = CompanyLogoResource
    list_display = ['name', 'display_order', 'is_active']
    list_filter = ['is_active']
    list_editable = ['display_order', 'is_active']
    search_fields = ['name']
    ordering = ['display_order', 'name']


@admin.register(Instructor)
class InstructorAdmin(ImportExportModelAdmin):
    resource_class = InstructorResource
    list_display = ['name', 'role', 'display_order', 'is_active']
    list_filter = ['is_active']
    list_editable = ['display_order', 'is_active']
    search_fields = ['name', 'role', 'bio']
    ordering = ['display_order', 'name']


@admin.register(Testimonial)
class TestimonialAdmin(ImportExportModelAdmin):
    resource_class = TestimonialResource
    list_display = ['name', 'company', 'category', 'testimonial_type', 'is_featured', 'display_order', 'is_active']
    list_filter = ['is_active', 'is_featured', 'category', 'testimonial_type']
    list_editable = ['display_order', 'is_featured', 'is_active']
    search_fields = ['name', 'company', 'content']
    ordering = ['display_order', '-is_featured']


@admin.register(SalaryReveal)
class SalaryRevealAdmin(ImportExportModelAdmin):
    resource_class = SalaryRevealResource
    list_display = ['name', 'previous_company', 'current_company', 'salary_before', 'salary_after', 'display_order', 'is_active']
    list_filter = ['is_active', 'current_company']
    list_editable = ['display_order', 'is_active']
    search_fields = ['name', 'previous_company', 'current_company']
    ordering = ['display_order']


@admin.register(Bonus)
class BonusAdmin(ImportExportModelAdmin):
    resource_class = BonusResource
    list_display = ['title', 'value', 'display_order', 'is_active']
    list_filter = ['is_active']
    list_editable = ['display_order', 'is_active']
    search_fields = ['title', 'description']
    ordering = ['display_order']


@admin.register(FAQ)
class FAQAdmin(ImportExportModelAdmin):
    resource_class = FAQResource
    list_display = ['question_preview', 'category', 'display_order', 'is_active']
    list_filter = ['is_active', 'category']
    list_editable = ['category', 'display_order', 'is_active']
    search_fields = ['question', 'answer']
    ordering = ['category', 'display_order']

    def question_preview(self, obj):
        return obj.question[:60] + '...' if len(obj.question) > 60 else obj.question
    question_preview.short_description = 'Question'


@admin.register(PainPoint)
class PainPointAdmin(ImportExportModelAdmin):
    resource_class = PainPointResource
    list_display = ['title', 'icon_name', 'display_order', 'is_active']
    list_filter = ['is_active', 'icon_name']
    list_editable = ['display_order', 'is_active']
    search_fields = ['title', 'description']
    ordering = ['display_order']


@admin.register(Transformation)
class TransformationAdmin(ImportExportModelAdmin):
    resource_class = TransformationResource
    list_display = ['before', 'after', 'display_order', 'is_active']
    list_filter = ['is_active']
    list_editable = ['display_order', 'is_active']
    search_fields = ['before', 'after']
    ordering = ['display_order']


@admin.register(Achievement)
class AchievementAdmin(ImportExportModelAdmin):
    resource_class = AchievementResource
    list_display = ['title', 'badge_text', 'display_order', 'is_active']
    list_filter = ['is_active']
    list_editable = ['display_order', 'is_active']
    search_fields = ['title', 'subtitle', 'description']
    ordering = ['display_order']
    fieldsets = (
        ('Content', {
            'fields': ('badge_text', 'title', 'subtitle', 'description')
        }),
        ('Highlights', {
            'fields': ('highlights',),
            'description': 'JSON array: [{"icon": "Trophy", "text": "1st Indian Team"}, ...]'
        }),
        ('Video', {
            'fields': ('video_url', 'video_thumbnail'),
            'classes': ('collapse',),
        }),
        ('Status', {
            'fields': ('display_order', 'is_active')
        }),
    )


@admin.register(WhyDifferentCard)
class WhyDifferentCardAdmin(ImportExportModelAdmin):
    resource_class = WhyDifferentCardResource
    list_display = ['title', 'icon_name', 'display_order', 'is_active']
    list_filter = ['is_active', 'icon_name']
    list_editable = ['display_order', 'is_active']
    search_fields = ['title', 'description']
    ordering = ['display_order']


@admin.register(MentorInsight)
class MentorInsightAdmin(ImportExportModelAdmin):
    resource_class = MentorInsightResource
    list_display = ['title', 'category', 'display_order', 'is_active']
    list_filter = ['is_active', 'category']
    list_editable = ['display_order', 'is_active']
    search_fields = ['title', 'description']
    ordering = ['display_order']
    fieldsets = (
        ('Content', {
            'fields': ('title', 'category', 'description')
        }),
        ('Video', {
            'fields': ('video_url', 'thumbnail_url'),
            'description': 'YouTube URL (regular or Shorts) and thumbnail image'
        }),
        ('Status', {
            'fields': ('display_order', 'is_active')
        }),
    )
