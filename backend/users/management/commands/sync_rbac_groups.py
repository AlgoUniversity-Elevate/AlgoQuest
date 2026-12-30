# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
from django.core.management.base import BaseCommand

from users.rbac import sync_rbac_groups


class Command(BaseCommand):
    help = "Create or update default RBAC groups (Student, TA, Instructor, Admin) and permissions."

    def handle(self, *args, **options):
        sync_rbac_groups()
        self.stdout.write(self.style.SUCCESS("RBAC groups and permissions synced."))
