import asyncio
import hashlib


async def embed_query(text: str) -> list[float]:
    """Simulates a call to an external embedding API."""
    await asyncio.sleep(0.08)
    digest = hashlib.sha256(text.encode()).digest()
    return [b / 255.0 for b in digest[:16]]


def to_pgvector_literal(embedding: list[float]) -> str:
    """Formats an embedding as pgvector's text input format, e.g. "[0.1,0.2,0.3]"."""
    return "[" + ",".join(str(value) for value in embedding) + "]"
