# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.conf import settings
from django.db import models


class CommunityThread(models.Model):
    KIND_CHOICES = [('discussion', 'Discussion'), ('question', 'Question'), ('announcement', 'Announcement')]

    cohort = models.ForeignKey('cohorts.Cohort', on_delete=models.CASCADE, related_name='community_threads')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='community_threads')
    title = models.CharField(max_length=255)
    body = models.TextField()
    kind = models.CharField(max_length=20, choices=KIND_CHOICES, default='discussion')
    is_pinned = models.BooleanField(default=False)
    accepted_reply = models.ForeignKey(
        'CommunityReply', null=True, blank=True, on_delete=models.SET_NULL,
        related_name='+',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_pinned', '-created_at']


class CommunityReply(models.Model):
    thread = models.ForeignKey(CommunityThread, on_delete=models.CASCADE, related_name='replies')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='community_replies')
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
