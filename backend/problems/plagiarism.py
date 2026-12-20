# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Lightweight plagiarism check hook for coding submissions.

Runs after grading on accepted submissions (or any configured verdict) and
flags unusually high normalized similarity against *other* users' submissions
for the same problem. Metadata is stored for staff/admin review only and is
never leaked to students.
"""
from __future__ import annotations

import io
import logging
import re
import tokenize
from difflib import SequenceMatcher

from django.conf import settings

logger = logging.getLogger(__name__)

_C_STYLE_COMMENTS = re.compile(r'//[^\n]*|/\*.*?\*/', re.DOTALL)


def normalize_source(code: str, language: str = 'python') -> str:
    """Strip comments and normalize whitespace for similarity comparison."""
    text = (code or '').replace('\r\n', '\n')
    if language == 'python':
        try:
            tokens = []
            reader = io.StringIO(text).readline
            for tok_type, tok_str, *_ in tokenize.generate_tokens(reader):
                if tok_type in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.ENCODING):
                    continue
                if tok_type == tokenize.STRING and not tokens:
                    # Skip module docstring
                    continue
                tokens.append(tok_str)
            return ' '.join(tokens)
        except tokenize.TokenError:
            pass
        text = re.sub(r'#[^\n]*', '', text)
    else:
        text = _C_STYLE_COMMENTS.sub('', text)

    return re.sub(r'\s+', ' ', text).strip()


def compute_similarity(source_a: str, source_b: str, language: str = 'python') -> float:
    norm_a = normalize_source(source_a, language)
    norm_b = normalize_source(source_b, language)
    if not norm_a or not norm_b:
        return 0.0
    return round(SequenceMatcher(None, norm_a, norm_b).ratio(), 4)


def run_plagiarism_hook(submission) -> dict:
    """Inspect ``submission`` against other users' accepted solutions.

    Updates ``plagiarism_status``, ``plagiarism_score``, and ``plagiarism_meta``
    on ``submission`` and returns a summary dict. Never raises on check errors
    so grading stays reliable.
    """
    enabled = getattr(settings, 'PLAGIARISM_CHECK_ENABLED', True)
    threshold = float(getattr(settings, 'PLAGIARISM_SIMILARITY_THRESHOLD', 0.90))
    if not enabled:
        return {'status': 'unchecked', 'score': None}

    try:
        from .models import Submission

        norm_target = normalize_source(submission.code, submission.language)
        if len(norm_target) < 40:
            # Trivial one-liners naturally collide across students.
            submission.plagiarism_status = Submission.PLAGIARISM_CLEAN
            submission.plagiarism_score = 0.0
            submission.plagiarism_meta = {
                'checked_against': 0,
                'threshold': threshold,
                'note': 'skipped_short_submission',
            }
            submission.save(update_fields=['plagiarism_status', 'plagiarism_score', 'plagiarism_meta'])
            return {'status': submission.plagiarism_status, 'score': 0.0}

        candidates = (
            Submission.objects.filter(
                problem=submission.problem,
                language=submission.language,
                verdict=Submission.VERDICT_AC,
            )
            .exclude(user=submission.user)
            .exclude(pk=submission.pk)
            .order_by('-created_at')
            .values('id', 'user_id', 'code')[:50]
        )

        best_score = 0.0
        best_match = None
        checked = 0
        for cand in candidates:
            checked += 1
            cand_norm = normalize_source(cand['code'], submission.language)
            if not cand_norm:
                continue
            score = round(SequenceMatcher(None, norm_target, cand_norm).ratio(), 4)
            if score > best_score:
                best_score = score
                best_match = cand

        flagged = best_score >= threshold and best_match is not None
        submission.plagiarism_status = (
            Submission.PLAGIARISM_FLAGGED if flagged else Submission.PLAGIARISM_CLEAN
        )
        submission.plagiarism_score = best_score
        meta = {
            'checked_against': checked,
            'threshold': threshold,
        }
        if flagged and best_match is not None:
            meta['matched_submission_id'] = best_match['id']
            meta['matched_user_id'] = best_match['user_id']
        submission.plagiarism_meta = meta
        submission.save(update_fields=['plagiarism_status', 'plagiarism_score', 'plagiarism_meta'])

        return {'status': submission.plagiarism_status, 'score': best_score}
    except Exception:
        logger.exception('Plagiarism hook failed for submission %s', submission.pk)
        return {'status': 'unchecked', 'score': None}
