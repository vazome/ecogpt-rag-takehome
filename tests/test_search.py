import asyncio

import httpx
import pytest

from app.main import app


class FakePool:
    def __init__(self, rows: list[dict], max_size: int) -> None:
        self.rows = rows
        self.slots = asyncio.Semaphore(max_size)

    def acquire(self) -> "FakePool":
        return self

    async def __aenter__(self) -> "FakePool":
        await self.slots.acquire()
        return self

    async def __aexit__(self, *exc: object) -> None:
        self.slots.release()
        pass

    async def fetch(self, sql: str, *params: object) -> list[dict]:
        return self.rows


async def fake_pool() -> FakePool:
    return FakePool(rows=[{"id": 1, "content": "practices"}])


async def fake_embed(text: str) -> list[float]:
    return [0.0] * 16


async def test_search_to_return(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.main.embed_query", fake_embed)
    monkeypatch.setattr("app.main.get_pool", fake_pool)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/search", params={"q": "practices"})
    assert resp.status_code == 200
