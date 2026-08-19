from fastapi import FastAPI

from app.db import get_pool
from app.embeddings import embed_query, to_pgvector_literal

app = FastAPI()


@app.get("/search")
async def search(q: str):
    """Returns the top-5 document chunks most similar to the query, by vector distance."""
    pool = await get_pool()
    query_vector = await embed_query(q)  # moved outside of conn
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, content, embedding <-> $1::vector AS distance "
            "FROM chunks ORDER BY distance LIMIT 5",
            to_pgvector_literal(query_vector),
        )
    return [{"id": r["id"], "content": r["content"]} for r in rows]
