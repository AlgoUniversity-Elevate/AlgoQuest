# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""CTF (Capture The Flag) models.

Concepts
--------
* ``CTFEvent``   – a container for challenges. ``kind='practice'`` is the
  always-on arena; ``kind='competition'`` is a time-boxed contest.
* ``Team``       – every participant plays inside a team. Solo players get an
  implicit team of one, which keeps scoring/solve logic uniform.
* ``Challenge``  – a task with a hashed flag, dynamic scoring, files and hints.
* ``Solve``      – first correct submission by a team (unique per challenge).
* ``Submission`` – audit log of every attempt (flag stored only as a hash).
"""
import hashlib
import hmac
import math
import secrets

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone


def _hash_flag(salt: str, flag: str) -> str:
    return hashlib.sha256(f'{salt}:{flag}'.encode()).hexdigest()


class CTFEvent(models.Model):
    KIND_PRACTICE = 'practice'
    KIND_COMPETITION = 'competition'
    KIND_CHOICES = [(KIND_PRACTICE, 'Practice arena'), (KIND_COMPETITION, 'Competition')]

    MODE_SOLO = 'solo'
    MODE_TEAM = 'team'
    MODE_CHOICES = [(MODE_SOLO, 'Solo only'), (MODE_TEAM, 'Teams allowed')]

    PHASE_UPCOMING = 'upcoming'
    PHASE_LIVE = 'live'
    PHASE_ENDED = 'ended'

    slug = models.SlugField(unique=True, max_length=80)
    title = models.CharField(max_length=160)
    tagline = models.CharField(max_length=240, blank=True)
    description = models.TextField(blank=True, help_text='Markdown supported.')
    rules = models.TextField(blank=True, help_text='Markdown supported.')
    prizes = models.TextField(blank=True)
    banner_url = models.URLField(blank=True)

    kind = models.CharField(max_length=20, choices=KIND_CHOICES, default=KIND_COMPETITION)
    team_mode = models.CharField(max_length=10, choices=MODE_CHOICES, default=MODE_TEAM)
    max_team_size = models.PositiveSmallIntegerField(default=4)

    starts_at = models.DateTimeField(null=True, blank=True, help_text='Leave empty for practice arena.')
    ends_at = models.DateTimeField(null=True, blank=True)
    freeze_at = models.DateTimeField(
        null=True, blank=True,
        help_text='Public scoreboard stops updating at this time (organizers still see live).',
    )

    cohort_slug = models.SlugField(
        max_length=80, blank=True,
        help_text='AlgoQuest cohort slug. With "require enrollment", only its students may play.',
    )
    require_enrollment = models.BooleanField(default=False)
    registration_open = models.BooleanField(default=True)
    is_published = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'ctf_events'
        ordering = ['-starts_at', '-created_at']
        constraints = [
            models.CheckConstraint(
                condition=Q(ends_at__isnull=True) | Q(starts_at__isnull=True) | Q(ends_at__gt=models.F('starts_at')),
                name='ctf_event_end_after_start',
            ),
        ]

    def __str__(self):
        return self.title

    @property
    def is_practice(self):
        return self.kind == self.KIND_PRACTICE

    def phase(self, now=None):
        if self.is_practice:
            return self.PHASE_LIVE
        now = now or timezone.now()
        if self.starts_at and now < self.starts_at:
            return self.PHASE_UPCOMING
        if self.ends_at and now >= self.ends_at:
            return self.PHASE_ENDED
        return self.PHASE_LIVE

    def is_frozen(self, now=None):
        now = now or timezone.now()
        # Once the event has ended the final standings are revealed.
        return bool(self.freeze_at and now >= self.freeze_at and self.phase(now) != self.PHASE_ENDED)


class Team(models.Model):
    event = models.ForeignKey(CTFEvent, on_delete=models.CASCADE, related_name='teams')
    name = models.CharField(max_length=60)
    invite_code = models.CharField(max_length=24, unique=True, editable=False)
    captain = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='ctf_captained_teams')
    is_solo = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ctf_teams'
        constraints = [
            models.UniqueConstraint(fields=['event', 'name'], name='ctf_team_unique_name_per_event'),
        ]

    def save(self, *args, **kwargs):
        if not self.invite_code:
            self.invite_code = secrets.token_urlsafe(9)
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.name} ({self.event.slug})'


class TeamMember(models.Model):
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='members')
    # Denormalised so one user can only be in one team per event (DB-enforced).
    event = models.ForeignKey(CTFEvent, on_delete=models.CASCADE, related_name='participants')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='ctf_memberships')
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ctf_team_members'
        constraints = [
            models.UniqueConstraint(fields=['event', 'user'], name='ctf_one_team_per_user_per_event'),
        ]
        ordering = ['joined_at']

    def __str__(self):
        return f'{self.user} @ {self.team}'


class Challenge(models.Model):
    CATEGORY_CHOICES = [
        ('web', 'Web'), ('crypto', 'Cryptography'), ('pwn', 'Binary Exploitation'),
        ('rev', 'Reverse Engineering'), ('forensics', 'Forensics'), ('stego', 'Steganography'),
        ('osint', 'OSINT'), ('misc', 'Misc'), ('dsa', 'Algorithms / Programming'),
    ]
    DIFFICULTY_CHOICES = [('easy', 'Easy'), ('medium', 'Medium'), ('hard', 'Hard'), ('insane', 'Insane')]
    TIER_CHOICES = [
        ('noob', 'Noob'), ('script-kiddie', 'Script Kiddie'), ('hacker', 'Hacker'),
        ('pro-hacker', 'Pro Hacker'), ('elite-hacker', 'Elite Hacker'),
        ('guru', 'Guru'), ('omniscient', 'Omniscient'),
    ]

    event = models.ForeignKey(CTFEvent, on_delete=models.CASCADE, related_name='challenges')
    title = models.CharField(max_length=160)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='misc')
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='easy')
    description = models.TextField(help_text='Markdown supported.')
    author_name = models.CharField(max_length=80, blank=True)
    tags = models.CharField(max_length=200, blank=True, help_text='Comma separated.')
    connection_info = models.CharField(max_length=300, blank=True, help_text='e.g. nc host 1337 or https://chal.example')

    # Scoring. decay=0 -> static points. Otherwise parabolic decay to min_points
    # once `decay` teams have solved the challenge.
    points = models.PositiveIntegerField(default=100)
    min_points = models.PositiveIntegerField(default=50)
    decay = models.PositiveIntegerField(default=0, help_text='Solves needed to reach min points. 0 = static scoring.')

    flag_hash = models.CharField(max_length=64, editable=False, blank=True)
    flag_salt = models.CharField(max_length=32, editable=False, blank=True)
    case_sensitive = models.BooleanField(default=True)
    max_attempts = models.PositiveIntegerField(default=0, help_text='Per team. 0 = unlimited.')

    tier = models.CharField(max_length=20, choices=TIER_CHOICES, default='noob')
    is_published = models.BooleanField(default=False)
    release_at = models.DateTimeField(null=True, blank=True, help_text='Optional timed release.')
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Set by the importers so re-running them updates instead of duplicating.
    key = models.SlugField(max_length=100, unique=True, null=True, blank=True)

    # Per-team instances (optional): a container started on demand for each team.
    image = models.CharField(max_length=200, blank=True, help_text='Docker image. Blank = no instances.')
    internal_port = models.PositiveIntegerField(null=True, blank=True, help_text='Port the image listens on.')
    connection_template = models.CharField(
        max_length=200, blank=True, help_text='Shown for a running instance, e.g. http://{host}:{port}')
    per_team_flags = models.BooleanField(
        default=False, help_text='Each team gets its own flag, passed to its instance as $FLAG.')
    flag_secret = models.CharField(max_length=64, editable=False, blank=True)

    class Meta:
        db_table = 'ctf_challenges'
        ordering = ['category', 'order', 'points', 'id']

    def __str__(self):
        return f'[{self.event.slug}] {self.title}'

    # -- flag handling (flags are never stored in plaintext) ----------------
    def set_flag(self, plain: str):
        self.flag_salt = secrets.token_hex(8)
        self.flag_hash = _hash_flag(self.flag_salt, plain if self.case_sensitive else plain.lower())

    def team_flag(self, team_id) -> str:
        digest = hmac.new(self.flag_secret.encode(), str(team_id).encode(), hashlib.sha256).hexdigest()
        return f'AQ{{{digest[:24]}}}'

    def check_flag(self, submitted: str, team=None) -> bool:
        if self.per_team_flags:
            if team is None or not self.flag_secret:
                return False
            return hmac.compare_digest(self.team_flag(team.pk).encode(), submitted.strip().encode())
        if not self.flag_hash:
            return False
        value = submitted.strip()
        if not self.case_sensitive:
            value = value.lower()
        return hmac.compare_digest(_hash_flag(self.flag_salt, value), self.flag_hash)

    # -- dynamic scoring -----------------------------------------------------
    def value_for(self, solve_count: int) -> int:
        if not self.decay or self.min_points >= self.points:
            return self.points
        n = max(solve_count - 1, 0)  # first solver still gets full points
        value = ((self.min_points - self.points) / (self.decay ** 2)) * (n ** 2) + self.points
        return max(self.min_points, math.ceil(value))

    def save(self, *args, **kwargs):
        if self.per_team_flags and not self.flag_secret:
            self.flag_secret = secrets.token_hex(32)
        super().save(*args, **kwargs)

    def clean(self):
        if self.image and not self.internal_port:
            raise ValidationError({'internal_port': 'Required when an image is set.'})
        if self.per_team_flags and not self.image:
            raise ValidationError({'per_team_flags': 'Needs an image: the instance is how a team gets its flag.'})

    @property
    def tag_list(self):
        return [t.strip() for t in self.tags.split(',') if t.strip()]


def challenge_upload_path(instance, filename):
    return f'ctf/{instance.challenge.event.slug}/{instance.challenge_id}/{filename}'


class ChallengeFile(models.Model):
    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name='files')
    file = models.FileField(upload_to=challenge_upload_path)
    name = models.CharField(max_length=200, blank=True)

    class Meta:
        db_table = 'ctf_challenge_files'

    def save(self, *args, **kwargs):
        if not self.name and self.file:
            self.name = self.file.name.rsplit('/', 1)[-1]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name or str(self.file)


class Hint(models.Model):
    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name='hints')
    content = models.TextField()
    cost = models.PositiveIntegerField(default=0, help_text='Points deducted from the team when unlocked.')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'ctf_hints'
        ordering = ['order', 'id']

    def __str__(self):
        return f'Hint {self.pk} for {self.challenge_id}'


class HintUnlock(models.Model):
    hint = models.ForeignKey(Hint, on_delete=models.CASCADE, related_name='unlocks')
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='hint_unlocks')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    cost = models.PositiveIntegerField(default=0)  # snapshot at unlock time
    unlocked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ctf_hint_unlocks'
        constraints = [models.UniqueConstraint(fields=['hint', 'team'], name='ctf_hint_unlock_once_per_team')]


class Submission(models.Model):
    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name='submissions')
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='submissions')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='ctf_submissions')
    flag_digest = models.CharField(max_length=64, help_text='SHA-256 of what was submitted (never the raw value).')
    is_correct = models.BooleanField(default=False)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'ctf_submissions'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['team', 'challenge']),
        ]


class Solve(models.Model):
    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name='solves')
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='solves')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='ctf_solves')
    is_first_blood = models.BooleanField(default=False)
    solved_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        db_table = 'ctf_solves'
        ordering = ['solved_at']
        constraints = [
            models.UniqueConstraint(fields=['challenge', 'team'], name='ctf_one_solve_per_team'),
            models.UniqueConstraint(fields=['challenge'], condition=Q(is_first_blood=True), name='ctf_one_first_blood'),
        ]


class Instance(models.Model):
    """A team's container for one challenge. Run by the instancer agent."""
    PENDING, RUNNING, STOPPING, STOPPED, FAILED = 'pending', 'running', 'stopping', 'stopped', 'failed'
    STATUS_CHOICES = [(s, s.title()) for s in (PENDING, RUNNING, STOPPING, STOPPED, FAILED)]
    ACTIVE = (PENDING, RUNNING)

    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name='instances')
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='instances')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=PENDING)
    host = models.CharField(max_length=200, blank=True)
    port = models.PositiveIntegerField(null=True, blank=True)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ctf_instances'
        ordering = ['-created_at']
        constraints = [models.UniqueConstraint(
            fields=['challenge', 'team'], condition=Q(status__in=['pending', 'running']),
            name='ctf_one_active_instance')]


class Writeup(models.Model):
    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name='writeups')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='ctf_writeups')
    content = models.TextField()
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'ctf_writeups'
        ordering = ['created_at']
        constraints = [models.UniqueConstraint(fields=['challenge', 'user'], name='ctf_one_writeup_per_user')]


class CheatAlert(models.Model):
    """Something an organizer should look at. Never acts on its own."""
    FOREIGN_FLAG, SHARED_IP = 'foreign_flag', 'shared_ip'
    KIND_CHOICES = [
        (FOREIGN_FLAG, "Submitted another team's flag"),
        (SHARED_IP, 'Solved from the same IP as another team'),
    ]

    kind = models.CharField(max_length=20, choices=KIND_CHOICES)
    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name='alerts')
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='alerts')
    other_team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ctf_cheat_alerts'
        ordering = ['-created_at']
        constraints = [models.UniqueConstraint(
            fields=['kind', 'challenge', 'team', 'other_team'], name='ctf_one_alert')]
