"""
Spool — vector memory over ChromaDB, persisted at ~/.nos/memory/.

save() and recall() are deliberately best-effort: both swallow every exception
and degrade to a no-op / empty string rather than propagating. A corrupt store
is detected on open and wiped-and-recreated (_reset). recall() output is fed
back into the intent-engine system prompt as "Relevant past commands" — note
that this is untrusted historical text re-entering the prompt that emits action
JSON (see README, prompt-injection section).
"""
import json
import shutil
import time
from pathlib import Path

import chromadb

_DB_PATH    = Path.home() / ".nos" / "memory"
_collection = None


def _get_collection():
    global _collection
    if _collection is not None:
        return _collection
    _collection = _open_collection()
    return _collection


def _open_collection():
    """Open ChromaDB collection. On corruption, wipe and recreate."""
    _DB_PATH.mkdir(parents=True, exist_ok=True)
    try:
        client = chromadb.PersistentClient(path=str(_DB_PATH))
        return client.get_or_create_collection("commands")
    except Exception:
        # DB is corrupt — wipe and start fresh
        _reset()
        client = chromadb.PersistentClient(path=str(_DB_PATH))
        return client.get_or_create_collection("commands")


def _reset():
    """Wipe the spool DB. Called on corruption."""
    global _collection
    _collection = None
    if _DB_PATH.exists():
        shutil.rmtree(_DB_PATH)
    _DB_PATH.mkdir(parents=True, exist_ok=True)


def save(user_input: str, intent: dict, result: str) -> None:
    """Store a completed command in the vector DB. Never raises."""
    try:
        col      = _get_collection()
        doc_id   = str(int(time.time() * 1000))
        document = f"Command: {user_input}\nIntent: {json.dumps(intent)}\nResult: {result}"
        col.add(
            documents=[document],
            ids=[doc_id],
            metadatas=[{"timestamp": time.time(), "user_input": user_input}],
        )
    except Exception:
        pass


def recall(user_input: str, n: int = 3) -> str:
    """Return formatted string of past relevant commands, or '' if none. Never raises."""
    try:
        col   = _get_collection()
        count = col.count()
        if count == 0:
            return ""
        results = col.query(query_texts=[user_input], n_results=min(n, count))
        docs    = results.get("documents", [[]])[0]
        return "\n\n".join(docs) if docs else ""
    except Exception:
        return ""
