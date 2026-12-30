# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import json
from django import forms
from django.contrib import admin
from django.utils.safestring import mark_safe
from users.admin_mixins import CohortScopedAdminMixin
from .models import Module, Lesson, Video, Notes, MCQ, HTMLEmbed, LessonPost, LessonReply




class DynamicOptionsWidget(forms.Widget):
    """Renders a dynamic list of text inputs instead of a raw JSON textarea."""

    def render(self, name, value, attrs=None, renderer=None):
        if isinstance(value, str):
            try:
                options = json.loads(value)
            except Exception:
                options = []
        elif isinstance(value, list):
            options = value
        else:
            options = []

        if not options:
            options = ['']

        # uid must be unique and safe for JS identifiers
        uid = name.replace('-', '_').replace('.', '_').replace('[', '_').replace(']', '_')

        rows_html = ''
        for i, opt in enumerate(options):
            label = chr(65 + i) if i < 26 else str(i + 1)
            safe_opt = str(opt).replace('&', '&amp;').replace('"', '&quot;').replace('<', '&lt;')
            rows_html += (
                f'<div class="mcq-row-{uid}" '
                f'style="display:flex;align-items:center;gap:8px;margin:4px 0;">'
                f'<span class="mcq-lbl-{uid}" '
                f'style="min-width:22px;font-weight:bold;">{label}.</span>'
                f'<input type="text" name="{name}" value="{safe_opt}" '
                f'style="flex:1;padding:5px 8px;box-sizing:border-box;" />'
                f'<button type="button" onclick="mcqDel(this,\'{uid}\')" '
                f'style="background:#c0392b;color:#fff;border:none;padding:3px 9px;'
                f'border-radius:3px;cursor:pointer;" title="Remove option">✕</button>'
                f'</div>\n'
            )

        js = (
            f'<script>'
            f'(function(){{'
            f'if(typeof window.mcqAdd==="undefined"){{'
            f'window.mcqAdd=function(uid,nm){{'
            f'var list=document.getElementById("mcq_rows_"+uid);'
            f'var cnt=list.querySelectorAll("[class=\'mcq-row-"+uid+"\']").length||'
            f'list.children.length;'
            f'var lbl=cnt<26?String.fromCharCode(65+cnt):(cnt+1);'
            f'var d=document.createElement("div");'
            f'd.className="mcq-row-"+uid;'
            f'd.style.cssText="display:flex;align-items:center;gap:8px;margin:4px 0;";'
            f'd.innerHTML="<span class=\'mcq-lbl-"+uid+"\' style=\'min-width:22px;font-weight:bold;\'>"+lbl+'
            f'".</span><input type=\'text\' name=\'"+nm+"\' style=\'flex:1;padding:5px 8px;box-sizing:border-box;\' />'
            f'<button type=\'button\' onclick=\'mcqDel(this,\\u0022"+uid+"\\u0022)\' '
            f'style=\'background:#c0392b;color:#fff;border:none;padding:3px 9px;border-radius:3px;cursor:pointer;\' '
            f'title=\'Remove option\'>✕</button>";'
            f'list.appendChild(d);'
            f'}};'
            f'window.mcqDel=function(btn,uid){{'
            f'var list=document.getElementById("mcq_rows_"+uid);'
            f'if(list.children.length>1){{'
            f'btn.parentElement.remove();'
            f'var lbls=list.querySelectorAll(".mcq-lbl-"+uid);'
            f'lbls.forEach(function(s,i){{s.textContent=(i<26?String.fromCharCode(65+i):(i+1))+"."}});'
            f'}}'
            f'}};'
            f'}}'
            f'}})()'
            f'</script>'
        )

        return mark_safe(
            f'<div id="mcq_wrap_{uid}">'
            f'<div id="mcq_rows_{uid}">{rows_html}</div>'
            f'<button type="button" onclick="mcqAdd(\'{uid}\',\'{name}\')" '
            f'style="margin-top:6px;background:#27ae60;color:#fff;border:none;'
            f'padding:5px 14px;border-radius:3px;cursor:pointer;font-size:13px;">'
            f'+ Add Option</button>'
            f'</div>'
            f'{js}'
        )

    def value_from_datadict(self, data, files, name):
  
        options = data.getlist(name)
        options = [o.strip() for o in options if o.strip()]
        return json.dumps(options)


class MCQAdminForm(forms.ModelForm):
    class Meta:
        model = MCQ
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['options'].widget = DynamicOptionsWidget()
        self.fields['options'].help_text = 'Add each answer option one by one.'
        self.fields['correct_answer'].help_text = (
            '0 = first option, 1 = second option, 2 = third option, etc.'
        )



class NotesAdminForm(forms.ModelForm):
    class Meta:
        model = Notes
        fields = '__all__'

    def clean(self):
        cleaned = super().clean()
        has_file = bool(cleaned.get('file'))
        has_url = bool((cleaned.get('file_url') or '').strip())
        if not has_file and not has_url:
            raise forms.ValidationError(
                'Provide either a file upload or a file URL — at least one is required.'
            )
        return cleaned


class VideoAdminForm(forms.ModelForm):
    class Meta:
        model = Video
        fields = '__all__'

    def clean(self):
        cleaned = super().clean()
        has_file = bool(cleaned.get('video_file'))
        has_url = bool((cleaned.get('video_url') or '').strip())
        if not has_file and not has_url:
            raise forms.ValidationError(
                'Provide either a video file upload or a video URL — at least one is required.'
            )
        return cleaned



class LessonInline(admin.TabularInline):
    model = Lesson
    fields = ('title', 'order', 'lesson_type', 'is_published', 'is_free_preview')
    extra = 0
    ordering = ('order',)


class VideoInline(admin.StackedInline):
    model = Video
    form = VideoAdminForm
    fields = ('title', 'instructor', 'instructor_name_override', 'video_url', 'video_file', 'content_notes', 'thumbnail_url', 'duration_seconds', 'provider', 'provider_video_id')
    extra = 0
    max_num = 1


class NotesInline(admin.StackedInline):
    model = Notes
    form = NotesAdminForm
    fields = ('title', 'file_url', 'file', 'file_type', 'file_size_bytes', 'allow_download', 'order')
    extra = 0


class HTMLEmbedInlineForm(forms.ModelForm):
    embed_html = forms.CharField(
        widget=forms.Textarea(attrs={
            'rows': 6,
            'style': 'width:100%; resize:vertical; max-height:300px; font-family:monospace; font-size:13px;',
        }),
        help_text="Paste raw HTML here — an &lt;iframe&gt; snippet, Loom, Figma, CodeSandbox, Google Form, etc."
    )

    class Meta:
        model = HTMLEmbed
        fields = '__all__'


class HTMLEmbedInline(admin.StackedInline):
    model = HTMLEmbed
    form = HTMLEmbedInlineForm
    fields = ('title', 'embed_html', 'order')
    extra = 0


class MCQInline(admin.StackedInline):
    model = MCQ
    form = MCQAdminForm
    fields = ('question', 'options', 'correct_answer', 'explanation', 'order')
    extra = 0



@admin.register(Module)
class ModuleAdmin(CohortScopedAdminMixin, admin.ModelAdmin):
    cohort_lookup = 'cohort_id'
    list_display = ('title', 'cohort', 'batch_label', 'order', 'is_published', 'lesson_count')
    list_filter = ('cohort', 'batches', 'is_published')
    search_fields = ('title', 'cohort__name', 'batches__name')
    ordering = ('cohort', 'order')
    list_editable = ('order', 'is_published')
    filter_horizontal = ('batches',)
    inlines = [LessonInline]

    def lesson_count(self, obj):
        return obj.lessons.count()
    lesson_count.short_description = 'Lessons'

    def batch_label(self, obj):
        names = [b.name for b in obj.batches.all()]
        return ', '.join(names) if names else '— all students —'
    batch_label.short_description = 'Batches'

    def formfield_for_manytomanyfield(self, db_field, request, **kwargs):
        if db_field.name == 'batches':
            from batches.models import Batch
            object_id = request.resolver_match.kwargs.get('object_id')
            if object_id:
                try:
                    module = Module.objects.get(pk=object_id)
                    kwargs['queryset'] = Batch.objects.filter(cohort=module.cohort)
                except Module.DoesNotExist:
                    kwargs['queryset'] = Batch.objects.all()
            else:
                kwargs['queryset'] = Batch.objects.all()
        return super().formfield_for_manytomanyfield(db_field, request, **kwargs)


@admin.register(Lesson)
class LessonAdmin(CohortScopedAdminMixin, admin.ModelAdmin):
    cohort_lookup = 'module__cohort_id'
    list_display = ('title', 'module', 'module_cohort', 'order', 'lesson_type', 'is_published', 'is_free_preview')
    list_filter = ('module__cohort', 'lesson_type', 'is_published')
    search_fields = ('title', 'module__title')
    inlines = [VideoInline, NotesInline, MCQInline, HTMLEmbedInline]

    def module_cohort(self, obj):
        return obj.module.cohort.name
    module_cohort.short_description = 'Cohort'


@admin.register(Video)
class VideoAdmin(CohortScopedAdminMixin, admin.ModelAdmin):
    cohort_lookup = 'lesson__module__cohort_id'
    form = VideoAdminForm
    list_display = ('title', 'lesson', 'instructor', 'instructor_name_override', 'provider', 'duration_seconds', 'created_at')
    list_filter = ('provider', 'instructor')
    search_fields = ('title', 'lesson__title', 'instructor__name', 'instructor_name_override')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(Notes)
class NotesAdmin(CohortScopedAdminMixin, admin.ModelAdmin):
    cohort_lookup = 'lesson__module__cohort_id'
    form = NotesAdminForm
    list_display = ('title', 'lesson', 'file_type', 'order')
    list_filter = ('file_type',)
    search_fields = ('title', 'lesson__title')


@admin.register(MCQ)
class MCQAdmin(CohortScopedAdminMixin, admin.ModelAdmin):
    cohort_lookup = 'lesson__module__cohort_id'
    form = MCQAdminForm
    list_display = ('__str__', 'lesson', 'order')
    search_fields = ('question', 'lesson__title')
    fields = ('lesson', 'question', 'options', 'correct_answer', 'explanation', 'order')


@admin.register(HTMLEmbed)
class HTMLEmbedAdmin(CohortScopedAdminMixin, admin.ModelAdmin):
    cohort_lookup = 'lesson__module__cohort_id'
    form = HTMLEmbedInlineForm
    list_display = ('__str__', 'lesson', 'order', 'created_at')
    list_filter = ('lesson__module__cohort',)
    search_fields = ('title', 'lesson__title')
    fields = ('lesson', 'title', 'embed_html', 'order')


@admin.register(LessonPost)
class LessonPostAdmin(CohortScopedAdminMixin, admin.ModelAdmin):
    cohort_lookup = 'lesson__module__cohort_id'
    list_display = ('user', 'lesson', 'is_pinned', 'edit_count', 'created_at')
    list_filter = ('is_pinned', 'lesson__module__cohort')
    search_fields = ('user__email', 'content', 'lesson__title')
    ordering = ('-is_pinned', '-created_at')


@admin.register(LessonReply)
class LessonReplyAdmin(CohortScopedAdminMixin, admin.ModelAdmin):
    cohort_lookup = 'post__lesson__module__cohort_id'
    list_display = ('user', 'post', 'edit_count', 'created_at')
    list_filter = ('post__lesson__module__cohort',)
    search_fields = ('user__email', 'content')
    ordering = ('-created_at',)
