# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.urls import path

from . import views

urlpatterns = [
    path('/summary', views.summary_view, name='gamification-summary'),
    path('/quests', views.quests_view, name='gamification-quests'),
    path('/quests/<int:user_quest_id>/claim', views.claim_quest_view, name='gamification-quest-claim'),
    path('/xp-history', views.xp_history_view, name='gamification-xp-history'),
    path('/leaderboard', views.global_seasonal_leaderboard_view, name='gamification-leaderboard'),
]
