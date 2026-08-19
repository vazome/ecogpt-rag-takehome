# Take-Home Task: RAG Retrieval Service

**Time budget:** 2-3 hours. Don't over-engineer this. A focused, working, tested solution beats a
polished but incomplete one.

## Constraints

- **No AI assistance.** Do not use ChatGPT, Copilot, Claude, or any other AI code-generation tool
  for this task. We expect you to explain every line and every decision from memory. Submissions
  that appear AI-generated will be disqualified.
- **Follow the coding standards below.** They're short. Treat them as you would a team style guide
  on day one.

## Coding standards

This project uses `ruff` for formatting and linting. A `pyproject.toml` is included with the
configuration. Before submitting, run:

```bash
pip install ruff
ruff check .
ruff format --check .
```

Beyond the linter:

- **Type annotations** on all function signatures you write or modify (arguments and return type).
- **New logic in its own module** under `app/`. Don't inline the reranker into `main.py`.
- **Async functions** for anything that awaits; plain `def` for pure compute.
- **No unnecessary abstractions.** If something is used once, it doesn't need a factory or a base
  class.

## Context

You're given a small FastAPI service that retrieves relevant document chunks for a user query
against a Postgres + `pgvector` store, and calls an external embedding API to vectorize each query.
It has a concurrency bug and a missing retrieval-quality step. Fix both.

## Setup

Requires Python 3.9+ and Docker.

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

docker compose up -d --wait # starts Postgres with pgvector, waits until it's ready
python scripts/seed.py      # seeds ~500 document chunks

uvicorn app.main:app --reload
```

`GET /search?q=<query>` returns the top-5 most similar chunks by vector distance. It works
correctly for a single request.

## Project layout

- `app/main.py`: the `/search` endpoint.
- `app/db.py`: the shared Postgres connection pool.
- `app/embeddings.py`: the embedding stub and the pgvector text-format helper.
- `scripts/seed.py`: populates the local database with synthetic document chunks.
- `loadtest.py`: the concurrency check for Task 1.
- `docker-compose.yml` / `scripts/init.sql`: local Postgres + pgvector, with the schema.

## Task 1: Fix the concurrency bug

The `/search` endpoint works correctly for a single request, but breaks under concurrent load.

Run the provided load test:

```bash
python loadtest.py
```

This fires 200 concurrent requests against `/search`. All 200 must succeed, and the total
elapsed time must stay under 4 seconds. Against the current code, it either fails some requests
or takes far longer than it should. Diagnose why, fix it, and get `loadtest.py` to pass
consistently.

Note: simply increasing the pool size won't pass the timing assertion. The fix should address the
root cause.

**Deliverable:** the fix, plus 2-4 sentences in `NOTES.md` explaining the actual mechanism. Not
"changed a setting": the reason the change works.

## Task 2: Add a reranking stage

The current `/search` endpoint retrieves the 5 nearest chunks by vector distance and returns them
directly. Vector similarity is a good first filter but often imprecise: two chunks can be
geometrically close in embedding space without being equally relevant to the query's intent.

Your task: change the retrieval to a two-stage pipeline.

1. **Retrieve broadly:** widen the vector search from `LIMIT 5` to `LIMIT 20`. This is your
   candidate pool: fast, cheap, recall-oriented.
2. **Rerank precisely:** score each of those 20 candidates against the original query using a
   second scoring function, then return only the top 5 by that new score.

Implementation guidance:

- Create a new module (e.g. `app/reranker.py`) for the scoring logic. Don't inline it in
  `main.py`.
- The scoring function should be a plain `def` (pure compute, no I/O). It receives the query
  string and a candidate's content, and returns a numeric score.
- You don't need a real ML model or external API. A simple heuristic is fine: token overlap
  (what fraction of query words appear in the chunk), BM25-style term frequency, or anything
  reasonable that demonstrates the two-stage shape.
- The endpoint's response shape stays the same: a list of `{"id": ..., "content": ...}` objects,
  just in a potentially different order than raw vector distance would produce.

**Deliverable:** the reranking stage, plus 2-3 sentences in `NOTES.md` on why a second stage is
worth the extra latency over returning raw vector-search order.

## Task 3: Tests

The project has no tests yet. Your job is to add a test suite that proves your implementation
works and would catch regressions.

Constraints:

- All tests go in the `tests/` directory.
- Tests must run with `pytest` alone (no running server, no Docker, no external services).
- Use mocks or fixtures to isolate from the real database and embedding API. FastAPI's
  `TestClient` or `httpx.ASGITransport` let you test the endpoint without starting a server.

**Every piece of code you write or modify must have corresponding test coverage.** This includes
the concurrency fix, the reranking module, and any helpers you introduce.

Cover at minimum:

- **Endpoint shape:** `/search` returns a JSON list of objects with `id` and `content` fields.
- **Concurrency fix:** a test that would fail against the original buggy code and passes against
  your fix. The expected approach: mock the pool with a limited number of connections and
  simulate concurrent callers (e.g. `asyncio.gather` with multiple calls). If the connection is
  held too long, the test should time out or fail.
- **Reranker unit tests:** test your scoring function directly: given a query and a chunk, does
  it return the expected score? Does sorting by score produce the expected order?
- **Reranker integration:** an end-to-end test showing that the endpoint returns results in a
  different order than raw vector distance for at least one crafted case.
- **Edge cases:** empty query string, query with no matching results, query where all candidates
  score equally.

Implementation guidance:

- Use `pytest` fixtures to set up and tear down mocks.
- Use `pytest.mark.asyncio` for async tests (already configured in `pyproject.toml`).
- Keep tests focused: one behavior per test function, descriptive names
  (e.g. `test_search_returns_list_of_id_and_content`).

## Submission

A zip of the project directory (including the `.git` folder) with your changes, `NOTES.md`, and a
single command to run your tests (should be just `pytest`). No slide deck, no README essay: the
code and the explanations are the submission.

## What we're evaluating

| Area | Weight | What "good" looks like |
|------|--------|------------------------|
| Task 1: fix | 20% | The bug is gone. `loadtest.py` passes consistently. |
| Task 1: explanation | 15% | NOTES.md correctly names the mechanism (connection held across an unrelated async wait under real concurrency) and explains why the fix addresses it. |
| Task 2: implementation | 15% | Two-stage shape is clear: broad retrieval, then a scoring pass. Lives in its own module. |
| Task 2: explanation | 10% | Explains the precision/recall trade-off or latency/quality trade-off coherently. |
| Task 3: tests | 30% | Full coverage of all new code. Concurrency test would actually catch a wrong fix. Reranker unit-tested independently. Edge cases handled. Tests run with `pytest` alone. |
| Code quality | 10% | Type annotations, clean naming, ruff-clean, no unnecessary abstractions. |

More than one valid fix exists for Task 1; any of them is fine as long as the explanation correctly
names the real mechanism. A plausible-looking fix that doesn't address that mechanism should still
fail `loadtest.py` under real concurrent load, so run it rather than only reading it.
