# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Pluggable code execution & grading engine.

Supports two backends selected via ``settings.CODE_JUDGE_BACKEND``:
* ``local``  – isolated Python subprocess runner intended for local dev, CI, and
               automated tests (supports ``python``). Enforces strict timeouts,
               output caps, isolated interpreter mode, and POSIX resource limits.
* ``judge0`` – HTTP adapter for a self-hosted or managed Judge0-compatible API
               (recommended for production and multi-language grading).
"""
from __future__ import annotations

import logging
import os
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass, field
from typing import Iterable, List, Optional

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

MAX_CODE_LENGTH = 65_536
MAX_OUTPUT_CHARS = 8_192
MAX_ERROR_CHARS = 2_048
TOTAL_JUDGE_BUDGET_MS = 9_000  # stay safely under the 10s SLA

JUDGE0_LANGUAGE_IDS = {
    'python': 71,      # Python 3.8+
    'cpp': 54,         # C++ (GCC)
    'java': 62,        # Java (OpenJDK)
    'javascript': 63,  # Node.js
}

JUDGE0_STATUS_MAP = {
    3: 'AC',
    4: 'WA',
    5: 'TLE',
    6: 'CE',
}


class JudgeConfigurationError(Exception):
    """Raised when the requested language or backend cannot be executed."""


@dataclass
class TestCaseResult:
    index: int
    is_sample: bool
    verdict: str
    passed: bool
    time_ms: int = 0
    input_data: Optional[str] = None
    expected_output: Optional[str] = None
    actual_output: Optional[str] = None
    error: str = ''

    def to_public_dict(self) -> dict:
        """Serialize for students — hidden test case I/O is never leaked."""
        data = {
            'index': self.index,
            'isSample': self.is_sample,
            'verdict': self.verdict,
            'passed': self.passed,
            'timeMs': self.time_ms,
        }
        if self.is_sample:
            data['input'] = self.input_data or ''
            data['expectedOutput'] = self.expected_output or ''
            data['actualOutput'] = self.actual_output or ''
            if self.error:
                data['error'] = self.error
        elif self.error and self.verdict in ('CE', 'RE', 'TLE'):
            data['error'] = self.error
        return data


@dataclass
class JudgeResult:
    verdict: str
    passed_tests: int
    total_tests: int
    execution_time_ms: int
    error_message: str = ''
    test_results: List[TestCaseResult] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            'verdict': self.verdict,
            'passedTests': self.passed_tests,
            'totalTests': self.total_tests,
            'executionTimeMs': self.execution_time_ms,
            'errorMessage': self.error_message,
            'testResults': [t.to_public_dict() for t in self.test_results],
        }

    def raw_test_results(self) -> list:
        return [asdict(t) for t in self.test_results]


def normalize_output(value: str) -> str:
    """Standard competitive-programming output normalization.

    Normalizes line endings, trims trailing whitespace on each line,
    and strips trailing blank lines.
    """
    lines = (value or '').replace('\r\n', '\n').replace('\r', '\n').split('\n')
    stripped = [line.rstrip() for line in lines]
    while stripped and stripped[-1] == '':
        stripped.pop()
    return '\n'.join(stripped)


def _truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + '\n... (output truncated)'


def _make_limit_preexec(cpu_seconds: int, memory_mb: int):
    """Build a POSIX preexec_fn to bound CPU time and (on Linux) memory."""
    def _apply():
        try:
            import resource
            resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds))
            if sys.platform.startswith('linux') and memory_mb > 0:
                mem_bytes = memory_mb * 1024 * 1024
                resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))
        except Exception:
            # Resource limits are best-effort across host OS environments.
            pass
    return _apply


def _judge_local_python(
    code: str,
    test_cases: list,
    time_limit_ms: int,
    memory_limit_mb: int,
) -> JudgeResult:
    # Fast syntax check so CE returns immediately without spawning subprocesses.
    try:
        compile(code, '<submission>', 'exec')
    except SyntaxError as exc:
        msg = f'SyntaxError on line {exc.lineno}: {exc.msg}'
        return JudgeResult(
            verdict='CE',
            passed_tests=0,
            total_tests=len(test_cases),
            execution_time_ms=0,
            error_message=_truncate(msg, MAX_ERROR_CHARS),
            test_results=[],
        )

    per_test_limit_s = max(0.2, min(time_limit_ms / 1000.0, 5.0))
    cpu_seconds = max(1, int(per_test_limit_s) + 1)
    start_overall = time.monotonic()
    deadline = start_overall + (TOTAL_JUDGE_BUDGET_MS / 1000.0)

    safe_env = {
        'PATH': os.environ.get('PATH', '/usr/bin:/bin'),
        'PYTHONDONTWRITEBYTECODE': '1',
        'PYTHONNOUSERSITE': '1',
        'PYTHONIOENCODING': 'utf-8',
    }

    results: List[TestCaseResult] = []
    passed = 0
    overall_verdict = 'AC'
    first_error = ''
    max_time_ms = 0

    preexec = _make_limit_preexec(cpu_seconds, memory_limit_mb) if os.name == 'posix' else None

    with tempfile.TemporaryDirectory(prefix='aq_judge_') as tmpdir:
        script_path = os.path.join(tmpdir, 'solution.py')
        with open(script_path, 'w', encoding='utf-8') as f:
            f.write(code)

        for idx, tc in enumerate(test_cases, start=1):
            remaining = deadline - time.monotonic()
            if remaining <= 0.05:
                tcr = TestCaseResult(
                    index=idx,
                    is_sample=tc.is_sample,
                    verdict='TLE',
                    passed=False,
                    time_ms=int(per_test_limit_s * 1000),
                    input_data=tc.input_data if tc.is_sample else None,
                    expected_output=tc.expected_output if tc.is_sample else None,
                    error='Total grading time budget exceeded.',
                )
                results.append(tcr)
                if overall_verdict == 'AC':
                    overall_verdict = 'TLE'
                    first_error = tcr.error
                continue

            timeout = min(per_test_limit_s, remaining)
            t0 = time.monotonic()
            try:
                proc = subprocess.run(
                    [sys.executable, '-I', '-B', script_path],
                    input=tc.input_data or '',
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    cwd=tmpdir,
                    env=safe_env,
                    preexec_fn=preexec,
                )
                elapsed_ms = int((time.monotonic() - t0) * 1000)
                max_time_ms = max(max_time_ms, elapsed_ms)

                if proc.returncode != 0:
                    stderr = _truncate((proc.stderr or '').strip() or f'Exited with code {proc.returncode}', MAX_ERROR_CHARS)
                    # Negative returncode SIGXCPU / SIGKILL often signals time limit
                    verdict = 'TLE' if proc.returncode in (-24, -9) and elapsed_ms >= int(timeout * 900) else 'RE'
                    tcr = TestCaseResult(
                        index=idx,
                        is_sample=tc.is_sample,
                        verdict=verdict,
                        passed=False,
                        time_ms=elapsed_ms,
                        input_data=tc.input_data if tc.is_sample else None,
                        expected_output=tc.expected_output if tc.is_sample else None,
                        actual_output=_truncate(proc.stdout or '', MAX_OUTPUT_CHARS) if tc.is_sample else None,
                        error=stderr if tc.is_sample else ('Runtime error on hidden test case.' if verdict == 'RE' else 'Time limit exceeded.'),
                    )
                    results.append(tcr)
                    if overall_verdict == 'AC':
                        overall_verdict = verdict
                        first_error = tcr.error
                    continue

                actual = normalize_output(proc.stdout)
                expected = normalize_output(tc.expected_output)
                if actual == expected:
                    passed += 1
                    results.append(
                        TestCaseResult(
                            index=idx,
                            is_sample=tc.is_sample,
                            verdict='AC',
                            passed=True,
                            time_ms=elapsed_ms,
                            input_data=tc.input_data if tc.is_sample else None,
                            expected_output=tc.expected_output if tc.is_sample else None,
                            actual_output=_truncate(proc.stdout or '', MAX_OUTPUT_CHARS) if tc.is_sample else None,
                        )
                    )
                else:
                    results.append(
                        TestCaseResult(
                            index=idx,
                            is_sample=tc.is_sample,
                            verdict='WA',
                            passed=False,
                            time_ms=elapsed_ms,
                            input_data=tc.input_data if tc.is_sample else None,
                            expected_output=tc.expected_output if tc.is_sample else None,
                            actual_output=_truncate(proc.stdout or '', MAX_OUTPUT_CHARS) if tc.is_sample else None,
                        )
                    )
                    if overall_verdict == 'AC':
                        overall_verdict = 'WA'

            except subprocess.TimeoutExpired:
                elapsed_ms = int((time.monotonic() - t0) * 1000)
                max_time_ms = max(max_time_ms, elapsed_ms)
                tcr = TestCaseResult(
                    index=idx,
                    is_sample=tc.is_sample,
                    verdict='TLE',
                    passed=False,
                    time_ms=elapsed_ms,
                    input_data=tc.input_data if tc.is_sample else None,
                    expected_output=tc.expected_output if tc.is_sample else None,
                    error=f'Time limit exceeded ({int(per_test_limit_s * 1000)} ms).',
                )
                results.append(tcr)
                if overall_verdict == 'AC':
                    overall_verdict = 'TLE'
                    first_error = tcr.error

    if not test_cases:
        overall_verdict = 'RE'
        first_error = 'No test cases configured for this problem.'

    return JudgeResult(
        verdict=overall_verdict,
        passed_tests=passed,
        total_tests=len(test_cases),
        execution_time_ms=max_time_ms,
        error_message=first_error,
        test_results=results,
    )


def _judge_judge0(
    code: str,
    language: str,
    test_cases: list,
    time_limit_ms: int,
    memory_limit_mb: int,
) -> JudgeResult:
    base_url = getattr(settings, 'JUDGE0_API_URL', '').rstrip('/')
    if not base_url:
        raise JudgeConfigurationError('JUDGE0_API_URL is not configured.')

    language_id = JUDGE0_LANGUAGE_IDS.get(language)
    if not language_id:
        raise JudgeConfigurationError(f'Unsupported language: {language}')

    headers = {'Content-Type': 'application/json'}
    api_key = getattr(settings, 'JUDGE0_API_KEY', '')
    if api_key:
        headers['X-Auth-Token'] = api_key
    rapidapi_host = getattr(settings, 'JUDGE0_RAPIDAPI_HOST', '')
    if rapidapi_host:
        headers['X-RapidAPI-Host'] = rapidapi_host
        headers['X-RapidAPI-Key'] = api_key

    results: List[TestCaseResult] = []
    passed = 0
    overall_verdict = 'AC'
    first_error = ''
    max_time_ms = 0
    cpu_limit_s = max(0.5, min(time_limit_ms / 1000.0, 5.0))
    mem_kb = max(16_384, min(memory_limit_mb * 1024, 512_000))

    for idx, tc in enumerate(test_cases, start=1):
        payload = {
            'source_code': code,
            'language_id': language_id,
            'stdin': tc.input_data or '',
            'expected_output': tc.expected_output or '',
            'cpu_time_limit': cpu_limit_s,
            'memory_limit': mem_kb,
        }
        try:
            resp = requests.post(
                f'{base_url}/submissions?base64_encoded=false&wait=true',
                json=payload,
                headers=headers,
                timeout=8,
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception as exc:
            logger.exception('Judge0 request failed for test %s', idx)
            raise JudgeConfigurationError(f'Judge service unavailable: {exc}') from exc

        status_id = (data.get('status') or {}).get('id', 0)
        verdict = JUDGE0_STATUS_MAP.get(status_id, 'RE')
        elapsed_ms = int(float(data.get('time') or 0) * 1000)
        max_time_ms = max(max_time_ms, elapsed_ms)

        stdout = data.get('stdout') or ''
        stderr = (data.get('compile_output') or data.get('stderr') or data.get('message') or '').strip()

        if verdict == 'AC':
            passed += 1
        elif overall_verdict == 'AC':
            overall_verdict = verdict
            first_error = _truncate(stderr, MAX_ERROR_CHARS) if stderr else ''

        results.append(
            TestCaseResult(
                index=idx,
                is_sample=tc.is_sample,
                verdict=verdict,
                passed=(verdict == 'AC'),
                time_ms=elapsed_ms,
                input_data=tc.input_data if tc.is_sample else None,
                expected_output=tc.expected_output if tc.is_sample else None,
                actual_output=_truncate(stdout, MAX_OUTPUT_CHARS) if tc.is_sample else None,
                error=_truncate(stderr, MAX_ERROR_CHARS) if (tc.is_sample or verdict == 'CE') else '',
            )
        )
        if verdict == 'CE':
            break

    return JudgeResult(
        verdict=overall_verdict,
        passed_tests=passed,
        total_tests=len(test_cases),
        execution_time_ms=max_time_ms,
        error_message=first_error,
        test_results=results,
    )


def get_available_languages() -> list[str]:
    backend = getattr(settings, 'CODE_JUDGE_BACKEND', 'local').lower()
    if backend == 'judge0' and getattr(settings, 'JUDGE0_API_URL', ''):
        return ['python', 'cpp', 'java', 'javascript']
    return ['python']


def judge_code(
    code: str,
    language: str,
    test_cases: Iterable,
    time_limit_ms: int = 2000,
    memory_limit_mb: int = 128,
) -> JudgeResult:
    """Execute ``code`` against ``test_cases`` and return a ``JudgeResult``."""
    cases = list(test_cases)
    backend = getattr(settings, 'CODE_JUDGE_BACKEND', 'local').lower()

    if backend == 'judge0':
        return _judge_judge0(code, language, cases, time_limit_ms, memory_limit_mb)

    # Local runner mode
    local_allowed = getattr(settings, 'CODE_JUDGE_LOCAL_ENABLED', settings.DEBUG)
    if not local_allowed:
        raise JudgeConfigurationError(
            'Local code execution is disabled when DEBUG=False. '
            'Configure JUDGE0_API_URL with CODE_JUDGE_BACKEND=judge0 for production grading.'
        )

    if language != 'python':
        raise JudgeConfigurationError(
            f'Language "{language}" requires the Judge0 backend. '
            'The local dev judge currently supports Python 3.'
        )

    return _judge_local_python(code, cases, time_limit_ms, memory_limit_mb)
