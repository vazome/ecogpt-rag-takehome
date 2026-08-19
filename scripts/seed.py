"""Populates the local database with synthetic document chunks.

Run after `docker compose up -d --wait`: `python scripts/seed.py`.
"""

import asyncio
import hashlib
import random
import sys
from pathlib import Path

import asyncpg

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.embeddings import to_pgvector_literal  # noqa: E402

TOPICS = [
    "billing",
    "authentication",
    "networking",
    "deployment",
    "monitoring",
    "storage",
    "search",
    "caching",
    "security",
    "onboarding",
]
SUBTOPICS = [
    "configuration",
    "troubleshooting",
    "best practices",
    "migration",
    "performance",
    "error handling",
    "setup",
    "integration",
]


def fake_embedding(text: str) -> list[float]:
    """Deterministic stand-in embedding: same text always produces the same vector.

    Uses the same scheme as `app.embeddings.embed_query`, so seeded content and
    query embeddings live in the same (synthetic) vector space.
    """
    digest = hashlib.sha256(text.encode()).digest()
    return [b / 255.0 for b in digest[:16]]


def generate_chunks(count: int) -> list[str]:
    """Generates `count` synthetic document chunks from a small topic/subtopic grid."""
    chunks = []
    for i in range(count):
        topic = random.choice(TOPICS)
        subtopic = random.choice(SUBTOPICS)
        chunks.append(
            f"Document chunk {i}: notes on {topic} {subtopic}. "
            f"This section covers common {topic} scenarios related to {subtopic}."
        )
    return chunks


async def main() -> None:
    """Seeds the local database with synthetic document chunks for development and testing.

    Clears any existing rows first, so this is safe to re-run after a fresh
    `docker compose up` or to reset local state.
    """
    conn = await asyncpg.connect("postgresql://postgres:postgres@localhost:5432/ragdb")
    try:
        await conn.execute("TRUNCATE TABLE chunks RESTART IDENTITY")
        chunks = generate_chunks(500)
        for content in chunks:
            embedding = fake_embedding(content)
            await conn.execute(
                "INSERT INTO chunks (content, embedding) VALUES ($1, $2::vector)",
                content,
                to_pgvector_literal(embedding),
            )
        print(f"Seeded {len(chunks)} chunks.")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
