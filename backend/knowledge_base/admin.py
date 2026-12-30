# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django import forms
from django.contrib import admin
from django.utils.safestring import mark_safe
from users.admin_mixins import CohortScopedAdminMixin
from .models import KnowledgeBase, KnowledgeBaseSection, KnowledgeBaseArticle


class MarkdownEditorWidget(forms.Textarea):
    """
    A textarea widget that renders a split editor/preview panel in Django admin.
    The preview is rendered live using marked.js loaded from CDN.
    """

    def render(self, name, value, attrs=None, renderer=None):
        # Build base textarea HTML
        if attrs is None:
            attrs = {}
        attrs.setdefault('style', '')
        attrs['style'] += (
            'width:100%;height:420px;font-family:monospace;'
            'font-size:13px;line-height:1.6;padding:8px;box-sizing:border-box;'
            'resize:vertical;'
        )
        textarea_html = super().render(name, value, attrs, renderer)

        # Derive a safe JS identifier from the field name
        uid = name.replace('-', '_').replace('.', '_').replace('[', '_').replace(']', '_')
        textarea_id = attrs.get('id', f'id_{name}')
        preview_id = f'md_preview_{uid}'

        html = f"""
<div style="display:flex;gap:16px;align-items:flex-start;">
  <!-- Editor panel -->
  <div style="flex:1;min-width:0;">
    <div style="font-size:11px;font-weight:600;color:#666;text-transform:uppercase;
                letter-spacing:.05em;margin-bottom:4px;">
      ✏️ Markdown Editor
    </div>
    {textarea_html}
    <div style="font-size:11px;color:#888;margin-top:4px;">
      Supports: # H1, ## H2, **bold**, *italic*, `code`, ``` code blocks ```, - lists, 1. numbered lists
    </div>
  </div>

  <!-- Preview panel -->
  <div style="flex:1;min-width:0;border:1px solid #ddd;border-radius:4px;
              background:#fff;padding:24px 28px;box-sizing:border-box;
              max-height:480px;overflow-y:auto;">
    <div style="font-size:11px;font-weight:600;color:#666;text-transform:uppercase;
                letter-spacing:.05em;margin-bottom:12px;">
      👁 Live Preview (Medium style)
    </div>
    <div id="{preview_id}" class="kb-medium-preview"></div>
  </div>
</div>

<script src="https://cdn.jsdelivr.net/npm/marked@13/marked.min.js"></script>
<style>
  #{preview_id} h1 {{
    font-size: 2em; font-weight: 700; margin: 0 0 .4em; line-height: 1.2;
    letter-spacing: -.02em; color: #111;
  }}
  #{preview_id} h2 {{
    font-size: 1.45em; font-weight: 700; margin: 1.4em 0 .4em; color: #111;
  }}
  #{preview_id} h3 {{
    font-size: 1.2em; font-weight: 600; margin: 1.2em 0 .35em; color: #222;
  }}
  #{preview_id} p {{ margin: .75em 0; line-height: 1.8; color: #292929; font-size: 15px; }}
  #{preview_id} ul, #{preview_id} ol {{
    padding-left: 1.6em; margin: .6em 0;
  }}
  #{preview_id} li {{ margin: .35em 0; line-height: 1.7; color: #292929; font-size: 15px; }}
  #{preview_id} code {{
    background: #f2f2f2; padding: 2px 6px; border-radius: 3px;
    font-family: 'Courier New', monospace; font-size: .88em; color: #c7254e;
  }}
  #{preview_id} pre {{
    background: #1e1e1e; color: #d4d4d4; padding: 16px; border-radius: 6px;
    overflow-x: auto; margin: 1em 0; font-size: 13px; line-height: 1.5;
  }}
  #{preview_id} pre code {{
    background: none; color: inherit; padding: 0; border-radius: 0;
  }}
  #{preview_id} blockquote {{
    border-left: 3px solid #ccc; padding: .4em 1em;
    color: #555; margin: 1em 0; font-style: italic;
  }}
  #{preview_id} strong {{ font-weight: 700; }}
  #{preview_id} em {{ font-style: italic; }}
  #{preview_id} a {{ color: #1a8917; text-decoration: underline; }}
  #{preview_id} hr {{
    border: none; border-top: 1px solid #e6e6e6; margin: 1.5em 0;
  }}
</style>
<script>
(function () {{
  function renderPreview() {{
    var ta = document.getElementById('{textarea_id}');
    var pv = document.getElementById('{preview_id}');
    if (!ta || !pv) return;
    if (typeof marked !== 'undefined') {{
      pv.innerHTML = marked.parse(ta.value || '');
    }}
  }}

  var ta = document.getElementById('{textarea_id}');
  if (ta) {{
    ta.addEventListener('input', renderPreview);
    // Initial render after a short delay so marked.js has loaded
    setTimeout(renderPreview, 300);
  }}
}})();
</script>
"""
        return mark_safe(html)


class ArticleAdminForm(forms.ModelForm):
    class Meta:
        model = KnowledgeBaseArticle
        fields = '__all__'
        widgets = {
            'content': MarkdownEditorWidget(),
        }


class KnowledgeBaseArticleInline(admin.StackedInline):
    model = KnowledgeBaseArticle
    form = ArticleAdminForm
    extra = 1
    ordering = ['order']
    fields = ['title', 'content', 'order', 'is_published']
    show_change_link = True


class KnowledgeBaseSectionInline(admin.StackedInline):
    model = KnowledgeBaseSection
    extra = 1
    ordering = ['order']
    fields = ['title', 'order', 'is_active']
    show_change_link = True


@admin.register(KnowledgeBase)
class KnowledgeBaseAdmin(CohortScopedAdminMixin, admin.ModelAdmin):
    cohort_lookup = 'cohort_id'
    list_display = ['cohort', 'title', 'section_count', 'is_active', 'updated_at']
    list_filter = ['is_active']
    search_fields = ['cohort__name', 'title']
    inlines = [KnowledgeBaseSectionInline]
    fieldsets = [
        ('Cohort', {
            'fields': ['cohort'],
        }),
        ('Details', {
            'fields': ['title', 'description', 'is_active'],
        }),
    ]

    @admin.display(description='Sections')
    def section_count(self, obj):
        return obj.sections.count()


@admin.register(KnowledgeBaseSection)
class KnowledgeBaseSectionAdmin(CohortScopedAdminMixin, admin.ModelAdmin):
    cohort_lookup = 'knowledge_base__cohort_id'
    list_display = ['title', 'knowledge_base', 'order', 'article_count', 'is_active', 'updated_at']
    list_filter = ['is_active', 'knowledge_base__cohort']
    search_fields = ['title', 'knowledge_base__cohort__name']
    ordering = ['knowledge_base', 'order']
    inlines = [KnowledgeBaseArticleInline]
    fieldsets = [
        ('Section', {
            'fields': ['knowledge_base', 'title', 'order', 'is_active'],
        }),
    ]

    @admin.display(description='Articles')
    def article_count(self, obj):
        return obj.articles.count()


@admin.register(KnowledgeBaseArticle)
class KnowledgeBaseArticleAdmin(CohortScopedAdminMixin, admin.ModelAdmin):
    cohort_lookup = 'section__knowledge_base__cohort_id'
    form = ArticleAdminForm
    list_display = ['title', 'section', 'order', 'is_published', 'updated_at']
    list_filter = ['is_published', 'section__knowledge_base__cohort']
    search_fields = ['title', 'section__title', 'section__knowledge_base__cohort__name']
    ordering = ['section', 'order']
    fieldsets = [
        ('Article', {
            'fields': ['section', 'title', 'order', 'is_published'],
        }),
        ('Content', {
            'fields': ['content'],
            'description': (
                'Write your article in Markdown format. '
                'The live preview on the right shows how it will look to students.'
            ),
        }),
    ]
