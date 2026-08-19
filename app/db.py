import asyncio

import asyncpg

# Lazily-initialized, process-wide connection pool, shared across all requests.
_pool: asyncpg.Pool | None = None

# Guards pool creation itself. Without this, many requests arriving before the
# pool exists would each see `_pool is None` and each call `create_pool()`
# independently (the `await` inside the check yields control before `_pool`
# gets set), creating far more real connections than `max_size` implies.
_pool_lock = asyncio.Lock()


async def get_pool() -> asyncpg.Pool:
    global _pool
    if _pool is None:
        async with _pool_lock:
            if _pool is None:  # re-check: another caller may have won the race
                _pool = await asyncpg.create_pool(
                    dsn="postgresql://postgres:postgres@localhost:5432/ragdb",
                    min_size=2,
                    max_size=5,
                )
    return _pool
