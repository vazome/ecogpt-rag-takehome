CREATE EXTENSION IF NOT EXISTS vector;

-- Dimension matches the stub embedding function in app/embeddings.py.
CREATE TABLE chunks (
    id SERIAL PRIMARY KEY,
    content TEXT NOT NULL,
    embedding vector(16) NOT NULL
);
