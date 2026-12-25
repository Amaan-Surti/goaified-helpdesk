"""Policy search. Each policy section is one chunk, stored in Postgres with pgvector.

The embedding model (bge-small) runs inside the container, so policy text and questions are not sent out for this step.
"""

import os
import re
from pathlib import Path

import psycopg
from fastembed import TextEmbedding
from pgvector.psycopg import register_vector

FOLDER = Path(__file__).parent.parent / "policies"
MIN_SCORE = 0.5         # only drops clear nonsense. Scores of covered and not-covered questions overlap (0.60 and 0.61 in
                        # scripts/check_search.py), so a cut-off cannot decide "not in our policies". The answer check does.
TOP = 4

_embedder = None


def embedder() -> TextEmbedding:
    global _embedder
    if _embedder is None:
        _embedder = TextEmbedding("BAAI/bge-small-en-v1.5", cache_dir=os.getenv("MODEL_DIR"))
    return _embedder


def database():
    conn = psycopg.connect(os.environ["RAG_DATABASE_URL"], connect_timeout=5)
    register_vector(conn)
    return conn


def split(markdown: str) -> list[tuple[str, str, str]]:
    """(document, section, body) for each "## " section."""
    title = re.search(r"^# (.+)$", markdown, re.M)[1].strip()
    parts = re.split(r"^## (.+)$", markdown, flags=re.M)[1:]
    return [(title, name.strip(), body.strip()) for name, body in zip(parts[::2], parts[1::2])]


def load_policies() -> int:
    """Runs at every start, so an edited policy is picked up by a restart. 40 short sections take about a second."""
    chunks = [c for file in sorted(FOLDER.glob("*.md")) for c in split(file.read_text(encoding="utf-8"))]
    vectors = embedder().embed([f"{doc}: {section}\n{body}" for doc, section, body in chunks])
    with database() as conn:
        conn.execute("DELETE FROM policy_chunks")
        with conn.cursor() as cur:
            cur.executemany("INSERT INTO policy_chunks (document, section, body, embedding) VALUES (%s, %s, %s, %s)",
                            [(*chunk, vector) for chunk, vector in zip(chunks, vectors)])
    return len(chunks)


def search(question: str, top: int = TOP, min_score: float = MIN_SCORE) -> list[dict]:
    vector = next(iter(embedder().query_embed(question)))
    with database() as conn:
        rows = conn.execute("""
            SELECT id, document, section, body, 1 - (embedding <=> %s) AS score
            FROM policy_chunks ORDER BY embedding <=> %s LIMIT %s""", (vector, vector, top)).fetchall()
    return [dict(id=r[0], document=r[1], section=r[2], text=r[3], score=round(float(r[4]), 3))
            for r in rows if r[4] >= min_score]
