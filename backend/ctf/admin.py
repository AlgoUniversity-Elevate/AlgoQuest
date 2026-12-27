# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import csv

from django import forms
from django.contrib import admin
from django.http import HttpResponse

from .models import (
    CheatAlert, CTFEvent, Challenge, ChallengeFile, Hint, HintUnlock, Instance, Solve, Submission,
    Team, TeamMember, Writeup,
)
from .scoring import build_scoreboard


class ChallengeAdminForm(forms.ModelForm):
    """Flags are write-only: stored salted+hashed, never displayed again."""
    flag = forms.CharField(
        required=False, widget=forms.PasswordInput(render_value=False),
        help_text='Enter the plaintext flag (e.g. AQ{...}). Leave blank to keep the current one.',
    )

    class Meta:
        model = Challenge
        exclude = ['flag_hash', 'flag_salt']

    def clean(self):
        data = super().clean()
        if not data.get('flag') and not data.get('per_team_flags') and not self.instance.flag_hash:
            self.add_error('flag', 'A flag is required.')
        return data


class ChallengeFileInline(admin.TabularInline):
    model = ChallengeFile
    extra = 0


class HintInline(admin.TabularInline):
    model = Hint
    extra = 0


@admin.register(Challenge)
class ChallengeAdmin(admin.ModelAdmin):
    form = ChallengeAdminForm
    list_display = ('title', 'event', 'category', 'difficulty', 'points', 'decay', 'is_published', 'release_at')
    list_filter = ('event', 'category', 'difficulty', 'is_published')
    search_fields = ('title', 'tags')
    inlines = [ChallengeFileInline, HintInline]
    actions = ['publish', 'unpublish']

    def save_model(self, request, obj, form, change):
        flag = form.cleaned_data.get('flag')
        if flag:
            obj.set_flag(flag.strip())
        elif change and 'case_sensitive' in form.changed_data:
            self.message_user(request, 'Case sensitivity changed: re-enter the flag for it to take effect.', level='warning')
        super().save_model(request, obj, form, change)

    @admin.action(description='Publish selected challenges')
    def publish(self, request, queryset):
        self.message_user(request, f'{queryset.update(is_published=True)} published.')

    @admin.action(description='Unpublish selected challenges')
    def unpublish(self, request, queryset):
        self.message_user(request, f'{queryset.update(is_published=False)} unpublished.')


@admin.register(CTFEvent)
class CTFEventAdmin(admin.ModelAdmin):
    list_display = ('title', 'kind', 'starts_at', 'ends_at', 'is_published', 'registration_open')
    list_filter = ('kind', 'is_published')
    search_fields = ('title', 'slug')
    prepopulated_fields = {'slug': ('title',)}
    actions = ['export_scoreboard_csv']

    @admin.action(description='Export final scoreboard (CSV, unfrozen)')
    def export_scoreboard_csv(self, request, queryset):
        if queryset.count() != 1:
            self.message_user(request, 'Select exactly one event.', level='error')
            return None
        event = queryset.first()
        rows, _ = build_scoreboard(event)
        resp = HttpResponse(content_type='text/csv')
        resp['Content-Disposition'] = f'attachment; filename="{event.slug}-scoreboard.csv"'
        w = csv.writer(resp)
        w.writerow(['rank', 'team', 'score', 'solves', 'last_solve_at'])
        for r in rows:
            w.writerow([r['rank'], r['team'], r['score'], r['solves'], r['last_solve_at']])
        return resp


class TeamMemberInline(admin.TabularInline):
    model = TeamMember
    extra = 0
    autocomplete_fields = ()
    raw_id_fields = ('user',)


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ('name', 'event', 'captain', 'is_solo', 'created_at')
    list_filter = ('event', 'is_solo')
    search_fields = ('name', 'captain__first_name', 'captain__external_id')
    raw_id_fields = ('captain',)
    inlines = [TeamMemberInline]


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'challenge', 'team', 'user', 'is_correct', 'ip_address')
    list_filter = ('is_correct', 'challenge__event')
    search_fields = ('user__first_name', 'user__external_id', 'team__name', 'challenge__title')
    readonly_fields = [f.name for f in Submission._meta.fields]

    def has_add_permission(self, request):
        return False


@admin.register(Solve)
class SolveAdmin(admin.ModelAdmin):
    list_display = ('solved_at', 'challenge', 'team', 'user', 'is_first_blood')
    list_filter = ('challenge__event', 'is_first_blood')
    raw_id_fields = ('user', 'team', 'challenge')


admin.site.register(HintUnlock)


@admin.register(CheatAlert)
class CheatAlertAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'kind', 'challenge', 'team', 'other_team')
    list_filter = ('kind', 'challenge__event')
    readonly_fields = [f.name for f in CheatAlert._meta.fields]

    def has_add_permission(self, request):
        return False


@admin.register(Writeup)
class WriteupAdmin(admin.ModelAdmin):
    list_display = ('challenge', 'user', 'is_approved', 'updated_at')
    list_filter = ('is_approved', 'challenge__event')
    raw_id_fields = ('user', 'challenge')
    actions = ['approve', 'reject']

    @admin.action(description='Approve selected writeups')
    def approve(self, request, queryset):
        self.message_user(request, f'{queryset.update(is_approved=True)} approved.')

    @admin.action(description='Hide selected writeups')
    def reject(self, request, queryset):
        self.message_user(request, f'{queryset.update(is_approved=False)} hidden.')


@admin.register(Instance)
class InstanceAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'challenge', 'team', 'status', 'host', 'port', 'expires_at')
    list_filter = ('status',)
    raw_id_fields = ('team', 'challenge')
    actions = ['stop']

    @admin.action(description='Stop selected instances')
    def stop(self, request, queryset):
        n = queryset.filter(status__in=Instance.ACTIVE).update(status=Instance.STOPPING)
        self.message_user(request, f'{n} stopping.')
