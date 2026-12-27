# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.apps import AppConfig


class CtfConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'ctf'
    verbose_name = 'CTF Arena'
