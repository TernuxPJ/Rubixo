"""Finite State Machine (FSM) with 4 storage backends: Memory, TTL, JSON, and SQLite WAL."""
from __future__ import annotations

import asyncio
import json
import os
import sqlite3
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union


class State:
    """Declarative state descriptor for multi-step bot conversations."""

    def __init__(self, name: Optional[str] = None, group: Optional[str] = None) -> None:
        self._name = name
        self._group = group

    def __set_name__(self, owner: type, name: str) -> None:
        self._group = owner.__name__
        self._name = name

    @property
    def state(self) -> str:
        if self._group and self._name:
            return f"{self._group}:{self._name}"
        return self._name or ""

    def __str__(self) -> str:
        return self.state

    def __repr__(self) -> str:
        return f"State({self.state!r})"

    def __eq__(self, other: object) -> bool:
        if isinstance(other, State):
            return self.state == other.state
        if isinstance(other, str):
            return self.state == other
        return False

    def __hash__(self) -> int:
        return hash(self.state)


class StatesGroup:
    """Base class for grouping related conversation states."""

    @classmethod
    def all_states(cls) -> Tuple[str, ...]:
        return tuple(
            v.state
            for v in cls.__dict__.values()
            if isinstance(v, State)
        )


StorageKey = Tuple[str, str]  # (chat_id, user_id)


class BaseStorage(ABC):
    @abstractmethod
    async def get_state(self, key: StorageKey) -> Optional[str]:
        ...

    @abstractmethod
    async def set_state(self, key: StorageKey, state: Optional[Union[str, State]]) -> None:
        ...

    @abstractmethod
    async def get_data(self, key: StorageKey) -> Dict[str, Any]:
        ...

    @abstractmethod
    async def set_data(self, key: StorageKey, data: Dict[str, Any]) -> None:
        ...

    async def update_data(self, key: StorageKey, **kwargs: Any) -> Dict[str, Any]:
        data = await self.get_data(key)
        data.update(kwargs)
        await self.set_data(key, data)
        return data

    async def clear(self, key: StorageKey) -> None:
        await self.set_state(key, None)
        await self.set_data(key, {})

    async def close(self) -> None:
        return None


class MemoryStorage(BaseStorage):
    """Fast in-memory FSM storage."""

    def __init__(self) -> None:
        self._states: Dict[StorageKey, Optional[str]] = {}
        self._data: Dict[StorageKey, Dict[str, Any]] = {}

    async def get_state(self, key: StorageKey) -> Optional[str]:
        return self._states.get(key)

    async def set_state(self, key: StorageKey, state: Optional[Union[str, State]]) -> None:
        val = state.state if isinstance(state, State) else state
        if val is None:
            self._states.pop(key, None)
        else:
            self._states[key] = val

    async def get_data(self, key: StorageKey) -> Dict[str, Any]:
        return dict(self._data.get(key, {}))

    async def set_data(self, key: StorageKey, data: Dict[str, Any]) -> None:
        if not data:
            self._data.pop(key, None)
        else:
            self._data[key] = dict(data)


class TTLMemoryStorage(MemoryStorage):
    """In-memory FSM storage with automatic per-key expiration (TTL seconds)."""

    def __init__(self, ttl_seconds: float = 1800.0) -> None:
        super().__init__()
        self.ttl_seconds = float(ttl_seconds)
        self._expires: Dict[StorageKey, float] = {}

    def _is_expired(self, key: StorageKey) -> bool:
        exp = self._expires.get(key)
        if exp is not None and time.monotonic() > exp:
            self._states.pop(key, None)
            self._data.pop(key, None)
            self._expires.pop(key, None)
            return True
        return False

    def _touch(self, key: StorageKey) -> None:
        self._expires[key] = time.monotonic() + self.ttl_seconds

    async def get_state(self, key: StorageKey) -> Optional[str]:
        if self._is_expired(key):
            return None
        return await super().get_state(key)

    async def set_state(self, key: StorageKey, state: Optional[Union[str, State]]) -> None:
        await super().set_state(key, state)
        if state is not None:
            self._touch(key)

    async def get_data(self, key: StorageKey) -> Dict[str, Any]:
        if self._is_expired(key):
            return {}
        return await super().get_data(key)

    async def set_data(self, key: StorageKey, data: Dict[str, Any]) -> None:
        await super().set_data(key, data)
        if data:
            self._touch(key)


class JSONFileStorage(BaseStorage):
    """Atomic JSON-file backed FSM storage."""

    def __init__(self, path: Union[str, Path] = "rubixo_fsm.json") -> None:
        self.path = Path(path)
        self._lock = asyncio.Lock()
        self._store: Dict[str, Dict[str, Any]] = {}
        if self.path.exists():
            try:
                self._store = json.loads(self.path.read_text(encoding="utf-8"))
            except Exception:
                self._store = {}

    @staticmethod
    def _k(key: StorageKey) -> str:
        return f"{key[0]}::{key[1]}"

    def _flush(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(self._store, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)

    async def get_state(self, key: StorageKey) -> Optional[str]:
        async with self._lock:
            return self._store.get(self._k(key), {}).get("state")

    async def set_state(self, key: StorageKey, state: Optional[Union[str, State]]) -> None:
        val = state.state if isinstance(state, State) else state
        async with self._lock:
            k = self._k(key)
            rec = self._store.setdefault(k, {"state": None, "data": {}})
            rec["state"] = val
            if rec["state"] is None and not rec["data"]:
                self._store.pop(k, None)
            self._flush()

    async def get_data(self, key: StorageKey) -> Dict[str, Any]:
        async with self._lock:
            return dict(self._store.get(self._k(key), {}).get("data", {}))

    async def set_data(self, key: StorageKey, data: Dict[str, Any]) -> None:
        async with self._lock:
            k = self._k(key)
            rec = self._store.setdefault(k, {"state": None, "data": {}})
            rec["data"] = dict(data)
            if rec["state"] is None and not rec["data"]:
                self._store.pop(k, None)
            self._flush()


class SQLiteStorage(BaseStorage):
    """Concurrent-safe WAL-mode SQLite FSM storage."""

    def __init__(self, path: Union[str, Path] = "rubixo_fsm.sqlite3") -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = asyncio.Lock()
        self._conn = sqlite3.connect(str(self.path), check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS rubixo_fsm (
                chat_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                state   TEXT,
                data    TEXT NOT NULL DEFAULT '{}',
                updated_at REAL NOT NULL,
                PRIMARY KEY (chat_id, user_id)
            )
            """
        )
        self._conn.commit()

    async def get_state(self, key: StorageKey) -> Optional[str]:
        async with self._lock:
            cur = self._conn.execute(
                "SELECT state FROM rubixo_fsm WHERE chat_id=? AND user_id=?",
                key,
            )
            row = cur.fetchone()
            return row[0] if row else None

    async def set_state(self, key: StorageKey, state: Optional[Union[str, State]]) -> None:
        val = state.state if isinstance(state, State) else state
        async with self._lock:
            cur = self._conn.execute(
                "SELECT data FROM rubixo_fsm WHERE chat_id=? AND user_id=?",
                key,
            )
            row = cur.fetchone()
            data_json = row[0] if row else "{}"
            self._conn.execute(
                """
                INSERT INTO rubixo_fsm (chat_id, user_id, state, data, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(chat_id, user_id) DO UPDATE SET state=excluded.state, updated_at=excluded.updated_at
                """,
                (key[0], key[1], val, data_json, time.time()),
            )
            self._conn.commit()

    async def get_data(self, key: StorageKey) -> Dict[str, Any]:
        async with self._lock:
            cur = self._conn.execute(
                "SELECT data FROM rubixo_fsm WHERE chat_id=? AND user_id=?",
                key,
            )
            row = cur.fetchone()
            return json.loads(row[0]) if row and row[0] else {}

    async def set_data(self, key: StorageKey, data: Dict[str, Any]) -> None:
        async with self._lock:
            cur = self._conn.execute(
                "SELECT state FROM rubixo_fsm WHERE chat_id=? AND user_id=?",
                key,
            )
            row = cur.fetchone()
            state_val = row[0] if row else None
            self._conn.execute(
                """
                INSERT INTO rubixo_fsm (chat_id, user_id, state, data, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(chat_id, user_id) DO UPDATE SET data=excluded.data, updated_at=excluded.updated_at
                """,
                (key[0], key[1], state_val, json.dumps(data, ensure_ascii=False), time.time()),
            )
            self._conn.commit()

    async def close(self) -> None:
        async with self._lock:
            self._conn.close()


class FSMContext:
    """Per-user conversation state helper bound to a storage backend."""

    def __init__(self, storage: BaseStorage, chat_id: str, user_id: str) -> None:
        self.storage = storage
        self.key: StorageKey = (str(chat_id), str(user_id))

    async def get_state(self) -> Optional[str]:
        return await self.storage.get_state(self.key)

    async def set_state(self, state: Optional[Union[str, State]]) -> None:
        await self.storage.set_state(self.key, state)

    async def get_data(self) -> Dict[str, Any]:
        return await self.storage.get_data(self.key)

    async def set_data(self, data: Dict[str, Any]) -> None:
        await self.storage.set_data(self.key, data)

    async def update_data(self, **kwargs: Any) -> Dict[str, Any]:
        return await self.storage.update_data(self.key, **kwargs)

    async def clear(self) -> None:
        await self.storage.clear(self.key)


__all__ = [
    "State",
    "StatesGroup",
    "BaseStorage",
    "MemoryStorage",
    "TTLMemoryStorage",
    "JSONFileStorage",
    "SQLiteStorage",
    "FSMContext",
]
