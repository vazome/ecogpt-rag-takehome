# Notes

## Task 1: Concurrency fix

**What was wrong and why your fix works (2-4 sentences):**

We have a hard limit of 5 connections. The issue was order of operation in app/main.py, `query_vector` held up other requests while not really doing anything within the connection. Analogy: coming to the city council without finished paperwork and holding the queue while filling it at the desk.
```python
async with pool.acquire() as conn:
    query_vector = await embed_query(q)
```
The fix is to move it upwards, outside of the connection, therefore each coming request can proceed with `query_vector` before  coming to the pool. Analogy: coming to the city council with paperwork already completed. 
```python
query_vector = await embed_query(q)
async with pool.acquire() as conn:
```
Measurements:

``` shell
(ecogpt-rag) ➜  ecogpt-rag-takehome git:(main) ✗ python loadtest.py
200/200 succeeded in 3.79s
(ecogpt-rag) ➜  ecogpt-rag-takehome git:(main) ✗ python loadtest.py
200/200 succeeded in 1.19s
```

![alt text](img/image.png)

**What else you considered and why you rejected it (1-3 sentences):**

The `gather` does not work, because `conn.fetch` depends on `embed_query` we can't parallel them. Inlining `embed_query` inside the `conn.fetch` will produce the same result because it is still within the connection. Bumping `max_size` only hides the symptom and does not scale well we will hit end-service limit sooner.


## Task 2: Reranking

**Why a second ranking stage is worth the extra latency (2-3 sentences):**

Because query within vector space is blind to exact matches, which is improvable by reranking. With reranking we take larger subset of content and match it with our query to produce top of most relevant results.


**What scoring approach you chose and why (1-2 sentences):**

I went with token overlap, even though it's blind to synonyms and word order, we can build upon it paired with vector search. For the query `storage best practices`, best chunks sat at ranks 10, 11, 15 and got promoted to the top 3.