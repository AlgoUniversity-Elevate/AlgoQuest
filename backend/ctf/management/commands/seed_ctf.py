# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0

import base64
import codecs
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from ctf.models import CTFEvent, Challenge, Hint


def _samples():
    b64 = base64.b64encode(b'AQ{base64_is_not_encryption}').decode()
    rot = codecs.encode('AQ{rot13_is_a_warmup}', 'rot13')
    return [
        dict(title='Warm-up: Base64', category='crypto', difficulty='easy', points=50, flag='AQ{base64_is_not_encryption}',
             description=f'Welcome to the arena! Decode this and submit the flag:\n\n`{b64}`',
             hints=[('Look at the trailing characters. What encoding uses `=` padding?', 0)]),
        dict(title='Caesar Salad', category='crypto', difficulty='easy', points=75, flag='AQ{rot13_is_a_warmup}',
             description=f'Julius sent us this message:\n\n`{rot}`\n\nHe always shifts by the same amount.',
             hints=[('ROT13 is its own inverse.', 10)]),
        dict(title='View Source', category='web', difficulty='easy', points=50, flag='AQ{inspect_element_ftw}',
             description='Developers sometimes leave things in HTML comments. Imagine a page whose source contains:\n\n`<!-- AQ{inspect_element_ftw} -->`\n\nSubmit the flag you would find.'),
        dict(title='Two Sum, Fast', category='dsa', difficulty='medium', points=150, flag='AQ{hash_map_o_n}', decay=20, min_points=60,
             description='What data structure turns the brute-force O(n²) Two-Sum into O(n)? Flag format: `AQ{<structure>_o_<n>}` using the exact words *hash_map* and *n*.'),
        dict(title='Strings of the Past', category='rev', difficulty='medium', points=200, flag='AQ{strings_finds_secrets}', decay=25, min_points=80,
             description='Which classic Unix tool dumps printable strings from a binary? Wrap the answer as `AQ{<tool>_finds_secrets}`.',
             hints=[('Its name is a plural noun.', 20), ('It ships with binutils.', 30)]),
        dict(title='Hidden in Plain Sight', category='stego', difficulty='medium', points=150, flag='AQ{lsb_is_sneaky}', decay=20, min_points=60,
             description='A common image steganography technique hides data in the least significant bit of pixel values. Flag: `AQ{<abbrev>_is_sneaky}`.'),
        dict(title='Whois the Owner?', category='osint', difficulty='hard', points=300, flag='AQ{open_source_intelligence}', decay=30, min_points=100,
             description='OSINT stands for something. Spell it out in lowercase with underscores inside `AQ{}`.'),
    ]


class Command(BaseCommand):
    help = 'Seed the CTF practice arena (idempotent).'

    def add_arguments(self, parser):
        parser.add_argument('--demo', action='store_true', help='Also create a demo competition.')

    def handle(self, *args, **opts):
        practice, _ = CTFEvent.objects.get_or_create(slug='practice', defaults=dict(
            title='Practice Arena', tagline='Always-on challenges. Learn at your own pace.',
            description='Sharpen your skills across web, crypto, reverse engineering, forensics and algorithms. '
                        'Solve challenges any time, climb the all-time leaderboard.',
            kind=CTFEvent.KIND_PRACTICE, team_mode=CTFEvent.MODE_SOLO, is_published=True,
        ))
        created = self._load(practice, _samples())
        if opts['demo']:
            now = timezone.now()
            demo, _ = CTFEvent.objects.get_or_create(slug='demo-ctf', defaults=dict(
                title='AlgoQuest Demo CTF', tagline='A 7-day team competition.',
                description='Dynamic scoring, first-blood bonuses and a live scoreboard.',
                rules='1. No attacking infrastructure.\n2. No sharing flags between teams.\n3. Have fun.',
                kind=CTFEvent.KIND_COMPETITION, team_mode=CTFEvent.MODE_TEAM, max_team_size=4,
                starts_at=now, ends_at=now + timedelta(days=7), freeze_at=now + timedelta(days=6, hours=20),
                is_published=True,
            ))
            created += self._load(demo, _samples())
        self.stdout.write(self.style.SUCCESS(f'Seeded {created} new challenge(s).'))

    def _load(self, event, samples):
        n = 0
        for s in samples:
            s = dict(s)
            hints = s.pop('hints', [])
            flag = s.pop('flag')
            ch, created = Challenge.objects.get_or_create(event=event, title=s.pop('title'), defaults={**s, 'is_published': True})
            if created:
                ch.set_flag(flag)
                ch.save()
                for i, (text, cost) in enumerate(hints):
                    Hint.objects.create(challenge=ch, content=text, cost=cost, order=i)
                n += 1
        return n
