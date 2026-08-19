# Notes

## Task 1: Concurrency fix

**What was wrong and why your fix works (2-4 sentences):**
We have a hard limit of 5 connections. The issue was order of operation in app/main.py, `query_vector` held up other connections while not really doing anything within the connection. An analogy is coming to the city council without finished paperwork and holding the queue while filling it at the desk.
```python
async with pool.acquire() as conn:
    query_vector = await embed_query(q)
```
The fix is to move it upwards, outside of the connection, therefore each coming request can proceed with `query_vector` before  coming to the pool. An analogy is coming to the city council with paperwork already completed. 
```python
query_vector = await embed_query(q)
async with pool.acquire() as conn:
```
Measurements:

![alt text](img/image.png)

**What else you considered and why you rejected it (1-3 sentences):**
The `gather` does not work, because `conn.fetch` depends on `embed_query` we can't parallel them. Inlining `embed_query` inside the `conn.fetch` will produce the same result because it is still withing the connection.



## Task 2: Reranking

**Why a second ranking stage is worth the extra latency (2-3 sentences):**

**What scoring approach you chose and why (1-2 sentences):**
