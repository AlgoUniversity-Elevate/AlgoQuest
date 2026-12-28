# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.contrib import admin

from .models import KnowledgeChunk


@admin.register(KnowledgeChunk)
class KnowledgeChunkAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'cohort',
        'source_type',
        'title',
        'chunk_index',
        'start_seconds',
        'owner',
        'updated_at',
    )
    list_filter = ('cohort', 'source_type')
    search_fields = ('title', 'content')
    readonly_fields = ('content_hash', 'created_at', 'updated_at')
