# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Enable pgvector and create an HNSW cosine-distance index on PostgreSQL.

Safely no-ops on SQLite or PostgreSQL instances where the ``vector`` extension
is not installed, so local development and unit tests continue to work with
the Python cosine-similarity fallback.
"""
from django.conf import settings
from django.db import migrations


def enable_pgvector_and_index(apps, schema_editor):
    connection = schema_editor.connection
    if connection.vendor != 'postgresql':
        return

    dim = int(getattr(settings, 'RAG_EMBEDDING_DIMENSION', 1024))
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT 1 FROM pg_available_extensions WHERE name = 'vector'"
        )
        if cursor.fetchone() is None:
            return

        cursor.execute('CREATE EXTENSION IF NOT EXISTS vector')
        # Reset cached flag so VectorField knows pgvector is now enabled
        if hasattr(connection, '_rag_pgvector_enabled'):
            delattr(connection, '_rag_pgvector_enabled')

        # Ensure column type is native vector(dim) if 0001_initial created it as text
        cursor.execute(
            """
            SELECT udt_name
            FROM information_schema.columns
            WHERE table_name = 'rag_knowledge_chunks'
              AND column_name = 'embedding'
            """
        )
        row = cursor.fetchone()
        if row and row[0] != 'vector':
            cursor.execute(
                f"ALTER TABLE rag_knowledge_chunks "
                f"ALTER COLUMN embedding TYPE vector({dim}) "
                f"USING embedding::vector({dim})"
            )

        cursor.execute(
            """
            CREATE INDEX IF NOT EXISTS rag_knowledge_chunks_embedding_hnsw_idx
            ON rag_knowledge_chunks
            USING hnsw (embedding vector_cosine_ops)
            """
        )


def drop_pgvector_index(apps, schema_editor):
    connection = schema_editor.connection
    if connection.vendor != 'postgresql':
        return
    with connection.cursor() as cursor:
        cursor.execute('DROP INDEX IF EXISTS rag_knowledge_chunks_embedding_hnsw_idx')


class Migration(migrations.Migration):

    dependencies = [
        ('rag', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(enable_pgvector_and_index, drop_pgvector_index),
    ]
