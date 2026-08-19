from typing import Any

from fastapi import FastAPI

from app.db import get_pool
from app.embeddings import embed_query, to_pgvector_literal
from app.reranker import score

app = FastAPI()


@app.get("/search")
async def search(q: str) -> list[dict[str, Any]]:
    """Gets top-5 doc chunks most similar to the query, by token overlap in vector distance."""
    pool = await get_pool()
    query_vector = await embed_query(q)
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, content, embedding <-> $1::vector AS distance "
            "FROM chunks ORDER BY distance LIMIT 20",
            to_pgvector_literal(query_vector),
        )

    top = sorted(rows, key=lambda r: score(q, r["content"]), reverse=True)[:5]
    return [{"id": r["id"], "content": r["content"]} for r in top]
