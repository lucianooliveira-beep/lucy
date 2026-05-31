"""
Memória da Lucy: SQLite (curto prazo) + ChromaDB (longo prazo / vetorial).
"""
from __future__ import annotations

import json
import sqlite3
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import config
from lucy.core.logger import get_logger

log = get_logger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    meta TEXT
);

CREATE TABLE IF NOT EXISTS facts (
    id TEXT PRIMARY KEY,
    ts REAL NOT NULL,
    key TEXT,
    value TEXT NOT NULL,
    tags TEXT
);

CREATE INDEX IF NOT EXISTS idx_conv_ts ON conversations(ts);
CREATE INDEX IF NOT EXISTS idx_facts_key ON facts(key);
"""


@dataclass
class Message:
    role: str
    content: str
    ts: float = 0.0
    meta: dict[str, Any] | None = None


class ShortTermMemory:
    def __init__(self, db_path: Path | str | None = None):
        self.db_path = Path(db_path or config.MEMORY_DB_PATH)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.db_path)
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._conn() as c:
            c.executescript(SCHEMA)

    def add_message(self, role: str, content: str, meta: dict | None = None) -> None:
        with self._conn() as c:
            c.execute(
                "INSERT INTO conversations (ts, role, content, meta) VALUES (?, ?, ?, ?)",
                (time.time(), role, content, json.dumps(meta) if meta else None),
            )

    def recent_messages(self, limit: int = 20) -> list[Message]:
        with self._conn() as c:
            rows = c.execute(
                "SELECT ts, role, content, meta FROM conversations ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        rows.reverse()
        return [
            Message(role=r[1], content=r[2], ts=r[0], meta=json.loads(r[3]) if r[3] else None)
            for r in rows
        ]

    def add_fact(self, value: str, key: str | None = None, tags: list[str] | None = None) -> str:
        fact_id = str(uuid.uuid4())
        with self._conn() as c:
            c.execute(
                "INSERT INTO facts (id, ts, key, value, tags) VALUES (?, ?, ?, ?, ?)",
                (fact_id, time.time(), key, value, ",".join(tags or [])),
            )
        return fact_id


class LongTermMemory:
    """Memória vetorial (ChromaDB), busca semântica."""

    def __init__(self, persist_path: Path | str | None = None):
        self.persist_path = Path(persist_path or config.VECTOR_DB_PATH)
        self.persist_path.mkdir(parents=True, exist_ok=True)
        self._client = None
        self._collection = None

    def _ensure(self):
        if self._collection is not None:
            return
        import chromadb  # type: ignore
        self._client = chromadb.PersistentClient(path=str(self.persist_path))
        self._collection = self._client.get_or_create_collection(
            name="lucy_memories",
            metadata={"description": "Memórias de longo prazo da Lucy"},
        )

    def remember(self, text: str, metadata: dict | None = None) -> str:
        self._ensure()
        mem_id = str(uuid.uuid4())
        meta = {"ts": time.time(), **(metadata or {})}
        self._collection.add(ids=[mem_id], documents=[text], metadatas=[meta])
        return mem_id

    def recall(self, query: str, k: int = 5) -> list[dict]:
        self._ensure()
        if self._collection.count() == 0:
            return []
        result = self._collection.query(query_texts=[query], n_results=k)
        out = []
        ids = result.get("ids", [[]])[0]
        docs = result.get("documents", [[]])[0]
        metas = result.get("metadatas", [[]])[0]
        for i, doc in enumerate(docs):
            out.append({"id": ids[i], "text": doc, "metadata": metas[i]})
        return out

    def count(self) -> int:
        self._ensure()
        return self._collection.count()


class Memory:
    def __init__(self):
        self.short = ShortTermMemory()
        self.long = LongTermMemory()

    def log_message(self, role: str, content: str, meta: dict | None = None) -> None:
        self.short.add_message(role, content, meta)

    def recent_history(self, limit: int = 20) -> list[Message]:
        return self.short.recent_messages(limit)

    def remember(self, text: str, tags: list[str] | None = None) -> str:
        meta = {"tags": ",".join(tags)} if tags else None
        self.short.add_fact(text, tags=tags)
        return self.long.remember(text, metadata=meta)

    def recall(self, query: str, k: int = 5) -> list[dict]:
        return self.long.recall(query, k=k)


_default: Memory | None = None


def get_memory() -> Memory:
    global _default
    if _default is None:
        _default = Memory()
    return _default
