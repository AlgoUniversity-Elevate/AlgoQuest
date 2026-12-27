# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Import challenges kept as files: ``<dir>/<key>/challenge.toml``.

Re-running updates in place (matched on the folder name), so solves and hint
unlocks survive. See docs/challenges.md for the format.
"""
import hashlib
import os
import tomllib
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify

from ctf.models import Challenge, CTFEvent

FIELDS = {'title', 'category', 'difficulty', 'tier', 'points', 'min_points', 'decay', 'description',
          'connection_info', 'author_name', 'tags', 'max_attempts', 'case_sensitive', 'order'}
EXTRA = {'event', 'flag', 'flag_env', 'files', 'hints', 'published', 'instance'}


class Command(BaseCommand):
    help = 'Create or update challenges from a directory of challenge.toml files.'

    def add_arguments(self, parser):
        parser.add_argument('directory')
        parser.add_argument('--dry-run', action='store_true', help='Validate only.')

    def handle(self, *args, directory, dry_run, **options):
        paths = sorted(Path(directory).glob('*/challenge.toml'))
        if not paths:
            raise CommandError(f'No */challenge.toml under {directory}')
        errors = []
        # One transaction: a broken challenge means nothing is imported.
        with transaction.atomic():
            for path in paths:
                try:
                    with transaction.atomic():
                        self._import(path, dry_run)
                except (CommandError, ValidationError, KeyError, ValueError, OSError) as exc:
                    errors.append(f'{path.parent.name}: {exc}')
            if errors:
                raise CommandError('Nothing imported.\n' + '\n'.join(errors))
            if dry_run:
                transaction.set_rollback(True)
        self.stdout.write(self.style.SUCCESS(f"{'Validated' if dry_run else 'Imported'} {len(paths)} challenge(s)."))

    def _import(self, path, dry_run):
        data = tomllib.loads(path.read_text(encoding='utf-8'))
        unknown = set(data) - FIELDS - EXTRA
        if unknown:
            raise CommandError(f'unknown keys: {", ".join(sorted(unknown))}')
        key = slugify(path.parent.name)
        event, _ = CTFEvent.objects.get_or_create(slug=data.get('event', 'practice'), defaults={
            'title': 'Practice Arena', 'kind': CTFEvent.KIND_PRACTICE, 'team_mode': CTFEvent.MODE_SOLO,
            'is_published': True})
        challenge = Challenge.objects.filter(key=key).first() or Challenge(key=key)
        challenge.event = event
        for field in FIELDS & set(data):
            setattr(challenge, field, data[field])
        challenge.is_published = data.get('published', True)

        instance = data.get('instance', {})
        challenge.image = instance.get('image', '')
        challenge.internal_port = instance.get('port')
        challenge.connection_template = instance.get('connection', '')
        challenge.per_team_flags = instance.get('per_team_flags', False)

        if not challenge.per_team_flags:
            flag = os.environ.get(data['flag_env'], '') if 'flag_env' in data else data.get('flag', '')
            if not flag:
                raise CommandError('set "flag", "flag_env" (with that variable set) or per_team_flags')
            challenge.set_flag(flag)
        challenge.full_clean(exclude=['flag_hash', 'flag_salt', 'flag_secret', 'key'])
        challenge.save()

        # Hints are matched by position so existing unlocks stay attached.
        hints = data.get('hints', [])
        existing = list(challenge.hints.order_by('order', 'id'))
        for index, hint in enumerate(hints):
            row = existing[index] if index < len(existing) else challenge.hints.model(challenge=challenge)
            row.content, row.cost, row.order = hint['content'], hint.get('cost', 0), index
            row.save()
        for extra in existing[len(hints):]:
            extra.delete()

        self._sync_files(challenge, path.parent, data.get('files', []), dry_run)

    def _sync_files(self, challenge, folder, names, dry_run):
        root = folder.resolve()
        sources = {}
        for name in names:
            source = (folder / name).resolve()
            if not source.is_relative_to(root) or not source.is_file():
                raise CommandError(f'file not found inside the challenge folder: {name}')
            sources[source.name] = source
        if dry_run:
            return
        for row in challenge.files.all():
            source = sources.get(row.name)
            if source and row.file.storage.exists(row.file.name):
                with row.file.open('rb') as current:
                    if hashlib.sha256(current.read()).digest() == hashlib.sha256(source.read_bytes()).digest():
                        del sources[row.name]
                        continue
            row.file.delete(save=False)
            row.delete()
        for name, source in sources.items():
            with source.open('rb') as handle:
                challenge.files.create(name=name, file=File(handle, name=name))
