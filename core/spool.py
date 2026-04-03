import json
import time
from pathlib import Path

import chromadb

_DB_PATH    = Path.home() / ".nos" / "memory"
_collection = None


def _get_collection():
    global _collection
    if _collection is None:
        _DB_PATH.mkdir(parents=True, exist_ok=True)
        client      = chromadb.PersistentClient(path=str(_DB_PATH))
        _collection = client.get_or_create_collection("commands")
    return _collection


def save(user_input: str, intent: dict, result: str):
    """Store a completed command in the vector DB."""
    col      = _get_collection()
    doc_id   = str(int(time.time() * 1000))
    document = f"Command: {user_input}\nIntent: {json.dumps(intent)}\nResult: {result}"
    col.add(
        documents=[document],
        ids=[doc_id],
        metadatas=[{"timestamp": time.time(), "user_input": user_input}],
    )


def recall(user_input: str, n: int = 3) -> str:
    """Return formatted string of past relevant commands, or '' if none."""
    col   = _get_collection()
    count = col.count()
    if count == 0:
        return ""
    results = col.query(query_texts=[user_input], n_results=min(n, count))
    docs    = results.get("documents", [[]])[0]
    if not docs:
        return ""
    return "\n\n".join(docs)
