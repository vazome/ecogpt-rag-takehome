import asyncio
import time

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

    async def fetch(self, sql: str, *params: object) -> list[dict]:
        return self.rows


async def fake_embed(text: str) -> list[float]:
    return [0.0] * 16


async def fake_slow_embed(text: str) -> list[float]:
    await asyncio.sleep(0.05)
    return [0.0] * 16


async def test_search_returns_list_of_id_and_content(monkeypatch: pytest.MonkeyPatch) -> None:
    pool = FakePool(rows=[{"id": 1, "content": "practices"}], max_size=5)

    async def fake_get_pool() -> FakePool:
        return pool

    monkeypatch.setattr("app.main.embed_query", fake_embed)
    monkeypatch.setattr("app.main.get_pool", fake_get_pool)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/search", params={"q": "storage"})
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
    assert set(resp.json()[0]) == {"id", "content"}


async def test_concurrent_requests_do_not_queue_on_pool(monkeypatch: pytest.MonkeyPatch) -> None:
    pool = FakePool(rows=[], max_size=2)

    async def fake_get_pool() -> FakePool:
        return pool

    monkeypatch.setattr("app.main.embed_query", fake_slow_embed)
    monkeypatch.setattr("app.main.get_pool", fake_get_pool)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        started = time.perf_counter()
        await asyncio.gather(*(client.get("/search", params={"q": "storage"}) for _ in range(20)))
        elapsed = time.perf_counter() - started
    assert elapsed < 0.2


async def test_no_results_returns_empty_list(monkeypatch: pytest.MonkeyPatch) -> None:
    pool = FakePool(rows=[], max_size=5)

    async def fake_get_pool() -> FakePool:
        return pool

    monkeypatch.setattr("app.main.embed_query", fake_embed)
    monkeypatch.setattr("app.main.get_pool", fake_get_pool)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/search", params={"q": "storage"})
    assert resp.status_code == 200
    assert resp.json() == []


async def test_reranker_order(monkeypatch: pytest.MonkeyPatch) -> None:
    pool = FakePool(
        rows=[{"id": 1, "content": "java lotus"}, {"id": 2, "content": "storage best practices"}],
        max_size=5,
    )

    async def fake_get_pool() -> FakePool:
        return pool

    monkeypatch.setattr("app.main.embed_query", fake_embed)
    monkeypatch.setattr("app.main.get_pool", fake_get_pool)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/search", params={"q": "storage"})
    assert [item["id"] for item in resp.json()] == [2, 1]


async def test_equal_scores_keep_order(monkeypatch: pytest.MonkeyPatch) -> None:
    pool = FakePool(
        rows=[{"id": 1, "content": "java lotus"}, {"id": 2, "content": "storage best practices"}],
        max_size=5,
    )

    async def fake_get_pool() -> FakePool:
        return pool

    monkeypatch.setattr("app.main.embed_query", fake_embed)
    monkeypatch.setattr("app.main.get_pool", fake_get_pool)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/search", params={"q": "adasd"})
    assert [item["id"] for item in resp.json()] == [1, 2]


async def test_empty_query(monkeypatch: pytest.MonkeyPatch) -> None:
    pool = FakePool(
        rows=[{"id": 1, "content": "java lotus"}, {"id": 2, "content": "storage best practices"}],
        max_size=5,
    )

    async def fake_get_pool() -> FakePool:
        return pool

    monkeypatch.setattr("app.main.embed_query", fake_embed)
    monkeypatch.setattr("app.main.get_pool", fake_get_pool)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/search", params={"q": ""})
    assert resp.status_code == 200
    assert [item["id"] for item in resp.json()] == [1, 2]
