"""Fires concurrent requests against /search and checks it holds up under load.

Run with the service already up: `python loadtest.py`.
"""

import asyncio
import time

import httpx


async def one_request(client: httpx.AsyncClient) -> bool:
    try:
        resp = await client.get(
            "http://localhost:8000/search", params={"q": "test query"}, timeout=5.0
        )
        return resp.status_code == 200
    except (httpx.TimeoutException, httpx.HTTPError):
        return False


async def main() -> None:
    # httpx.AsyncClient defaults to max_connections=100, which would cap this
    # test's own concurrency below 200 and confound the measurement with the
    # test client's limits rather than only the server's. Raise it so the
    # server is genuinely the only bottleneck being measured.
    limits = httpx.Limits(max_connections=250, max_keepalive_connections=250)
    async with httpx.AsyncClient(limits=limits) as client:
        start = time.monotonic()
        results = await asyncio.gather(*[one_request(client) for _ in range(200)])
        elapsed = time.monotonic() - start

    success_count = sum(results)
    print(f"{success_count}/200 succeeded in {elapsed:.2f}s")
    assert success_count == 200, f"only {success_count}/200 requests succeeded"
    assert elapsed < 4.0, f"took {elapsed:.2f}s, expected under 4.0s for a correctly concurrent fix"


if __name__ == "__main__":
    asyncio.run(main())
