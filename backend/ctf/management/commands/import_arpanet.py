# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Score the Arpanet wargame: the password a level hands you is its flag.

The image derives those passwords from ARPANET_SECRET (see
arpanet/setup/setup_levels.sh), and this derives the same ones.
"""
import hashlib
import hmac

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from ctf.models import Challenge, CTFEvent

LEVELS = [
    'Log in and read the welcome file.', 'Read a file in your home directory.', 'A file name with spaces.',
    'A hidden file.', 'One readable file among binary ones.', 'A file of exactly 1033 bytes.',
    'A file with a particular owner and group.', 'A word in a large file.', 'The only line that is not repeated.',
    'Encoded data.', 'Rotated letters.', 'A hex dump.', 'Several layers of compression.', 'An SSH private key.',
    'Submit a password to a local port.', 'The same, over TLS.', 'Find the right port in a range.',
    'Compare two files.', 'A shell that logs you out.', 'A setuid program.', 'Brute force a PIN.',
    'A scheduled job.', 'Read a scheduled script.', 'A job that runs your script.', 'Brute force a network service.',
    'Reverse a setuid program.', 'A restricted shell.', 'Git history.', 'Git branches.', 'A deleted file in git.',
    'A repository that reacts to what you commit.', 'A git hook.', 'A shell that uppercases everything.',
    'The final file.',
]


def derive(secret: str, label: str) -> str:
    return hmac.new(secret.encode(), label.encode(), hashlib.sha256).hexdigest()[:32]


def level_flag(secret: str, level: int) -> str:
    if level == len(LEVELS) - 1:
        return f'AQ{{{derive(secret, "arpanet-final")}}}'
    return derive(secret, f'arpanet{level + 1}')


class Command(BaseCommand):
    help = 'Create or update the Arpanet levels as challenges.'

    def add_arguments(self, parser):
        parser.add_argument('--event', default='practice')

    def handle(self, *args, event, **options):
        if len(settings.ARPANET_SECRET) < 32:
            raise CommandError('Set ARPANET_SECRET (32+ characters) to the value the image was built with.')
        ctf_event, _ = CTFEvent.objects.get_or_create(slug=event, defaults={
            'title': 'Practice Arena', 'kind': CTFEvent.KIND_PRACTICE, 'team_mode': CTFEvent.MODE_SOLO,
            'is_published': True})
        for level, topic in enumerate(LEVELS):
            challenge = Challenge.objects.filter(key=f'arpanet-{level}').first() or Challenge(key=f'arpanet-{level}')
            last = level == len(LEVELS) - 1
            start = 'arpanet0 / arpanet0' if level == 0 else f'arpanet{level}, with the password from level {level - 1}'
            challenge.event = ctf_event
            challenge.title = f'Arpanet Level {level}'
            challenge.category, challenge.tier = 'misc', 'script-kiddie'
            challenge.difficulty = 'easy' if level < 10 else 'medium' if level < 20 else 'hard'
            challenge.points, challenge.order = 25 + level * 5, level
            challenge.description = (
                f'{topic}\n\nLog in as {start}. The flag is '
                + ('the `AQ{...}` value in your home directory.' if last else 'the password for the next level.'))
            challenge.connection_info = f'ssh arpanet{level}@{settings.ARPANET_HOST} -p 2220'
            challenge.is_published = True
            challenge.set_flag(level_flag(settings.ARPANET_SECRET, level))
            challenge.save()
        self.stdout.write(self.style.SUCCESS(f'{len(LEVELS)} Arpanet levels ready.'))
