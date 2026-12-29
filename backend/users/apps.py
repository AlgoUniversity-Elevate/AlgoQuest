# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
import importlib

from django.apps import AppConfig
from django.db.models.signals import post_migrate


def _ensure_rbac_groups(sender, **kwargs):
    from users.rbac import sync_rbac_groups

    sync_rbac_groups()


class UsersConfig(AppConfig):
    name = "users"

    def ready(self):
        importlib.import_module("users.signals")
        post_migrate.connect(_ensure_rbac_groups)
