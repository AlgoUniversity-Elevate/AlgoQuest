# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""pgvector-compatible Django model field with transparent SQLite/JSON fallback.

On PostgreSQL databases where the ``vector`` extension (pgvector) is installed,
this stores embeddings in a native ``vector(N)`` column so we can build an HNSW
index and run cosine distance queries (``<=>``) directly in SQL.

On SQLite (local dev / unit tests) or PostgreSQL instances without the pgvector
extension, it transparently stores the same JSON-formatted float array in a
``text`` column and the retriever computes exact cosine similarity in Python.
"""
import json
from django.db import models


def format_vector_literal(values: list[float]) -> str:
    """Format a Python list of floats as a pgvector / JSON literal: ``[0.1,0.2,...]``."""
    return '[' + ','.join(f'{float(v):.6f}' for v in values) + ']'


def parse_vector_value(value) -> list[float] | None:
    if value is None:
        return None
    if isinstance(value, (list, tuple)):
        return [float(v) for v in value]
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return None
        parsed = json.loads(raw)
        return [float(v) for v in parsed]
    raise TypeError(f'Unsupported vector value type: {type(value)!r}')


def pgvector_is_enabled(connection) -> bool:
    """Return True if ``connection`` is PostgreSQL with the ``vector`` extension installed."""
    if connection.vendor != 'postgresql':
        return False
    cache_attr = '_rag_pgvector_enabled'
    cached = getattr(connection, cache_attr, None)
    if cached is not None:
        return cached
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1 FROM pg_extension WHERE extname = 'vector'")
            enabled = cursor.fetchone() is not None
    except Exception:
        enabled = False
    setattr(connection, cache_attr, enabled)
    return enabled


class VectorField(models.Field):
    """Stores a fixed-dimension dense embedding vector (pgvector on Postgres, JSON text otherwise)."""

    description = 'Dense vector embedding (pgvector on PostgreSQL, JSON text fallback)'

    def __init__(self, dimensions: int = 1024, *args, **kwargs):
        self.dimensions = int(dimensions)
        super().__init__(*args, **kwargs)

    def deconstruct(self):
        name, path, args, kwargs = super().deconstruct()
        kwargs['dimensions'] = self.dimensions
        return name, path, args, kwargs

    def db_type(self, connection):
        if pgvector_is_enabled(connection):
            return f'vector({self.dimensions})'
        return 'text'

    def from_db_value(self, value, expression, connection):
        return parse_vector_value(value)

    def to_python(self, value):
        return parse_vector_value(value)

    def get_prep_value(self, value):
        if value is None:
            return None
        vec = parse_vector_value(value)
        if vec is None:
            return None
        if len(vec) != self.dimensions:
            raise ValueError(
                f'Expected embedding of dimension {self.dimensions}, got {len(vec)}.'
            )
        return format_vector_literal(vec)
