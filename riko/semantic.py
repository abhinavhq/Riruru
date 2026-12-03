"""Optional local embedding retrieval, with keyword memory available during outages."""
import json
from time import monotonic

import numpy as np
import requests

_retry_at = 0


def recall(text, rows, limit=6):
    """Return ranked facts using Ollama embeddings. No model is downloaded here."""
    global _retry_at
    if monotonic() < _retry_at or not rows:
        return []
    from riko.memory import _database
    try:
        with _database() as db:
            db.execute("CREATE TABLE IF NOT EXISTS embeddings(fact TEXT PRIMARY KEY, vector TEXT NOT NULL)")
            cached = dict(db.execute("SELECT fact,vector FROM embeddings"))
        missing = [fact for fact in rows if fact not in cached][:64]
        with requests.Session() as session:
            session.trust_env = False
            response = session.post("http://127.0.0.1:11434/api/embed",
                                    json={"model": "nomic-embed-text", "input": [text, *missing],
                                          "keep_alive": "2m"}, timeout=(2, 8))
            response.raise_for_status()
            vectors = response.json()["embeddings"]
        if len(vectors) != len(missing) + 1:
            raise ValueError("Embedding count mismatch.")
        query = np.asarray(vectors[0], dtype=float)
        if query.ndim != 1 or not np.isfinite(query).all() or not np.linalg.norm(query):
            raise ValueError("Invalid query embedding.")
        with _database() as db:
            for fact, vector in zip(missing, vectors[1:]):
                value = np.asarray(vector, dtype=float)
                if value.shape != query.shape or not np.isfinite(value).all():
                    raise ValueError("Invalid fact embedding.")
                cached[fact] = json.dumps(vector)
                db.execute("INSERT OR REPLACE INTO embeddings VALUES (?,?)", (fact, cached[fact]))
        ranked = []
        for fact in rows:
            if fact not in cached:
                continue
            vector = np.asarray(json.loads(cached[fact]), dtype=float)
            if vector.shape != query.shape:
                continue
            denominator = np.linalg.norm(query) * np.linalg.norm(vector)
            if denominator:
                ranked.append((float(np.dot(query, vector) / denominator), fact))
        return [fact for _, fact in sorted(ranked, reverse=True)[:limit]]
    except (requests.RequestException, ValueError, KeyError, TypeError):
        _retry_at = monotonic() + 60
        print("[memory] Local embeddings unavailable. Using keyword memory.")
        return []
