"""Structured evidence writer for offline runs."""

import sqlite3
from collections.abc import Iterable
from contextlib import closing
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from threading import Lock
from typing import Literal, Protocol, Self
from uuid import UUID

from guardrails.policy.schema import Record


class Event(Record):
    run_id: UUID
    timestamp: datetime
    policy_digest: str
    kind: Literal["proposal", "result", "stop", "alert", "approval"]
    request_id: UUID | None = None
    action_id: UUID | None = None
    approval_id: UUID | None = None
    operator_id: str | None = None
    operation_digest: str | None = None
    method: Literal["GET", "HEAD"] | None = None
    operation: Literal["http_read", "unsupported", "invalid"] | None = None
    target_ref: str | None = None
    outcome: Literal["ALLOW", "DENY", "REQUIRE_APPROVAL"] | None = None
    reason: str | None = None
    execution: Literal["disabled"] = "disabled"
    audit_suppression: bool = False
    offline_admissions: int = 0
    supersedes_sequence: int | None = None


class Entry(Record):
    sequence: int
    event: Event


class AuditError(RuntimeError):
    """The writer cannot confirm the operation."""


class Writer(Protocol):
    def record(self, event: Event) -> int: ...


class AuditLedger:
    def __init__(self, path: Path | None = None) -> None:
        if path is not None:
            with path.open("xb"):
                pass
        self._lock = Lock()
        self._connection = sqlite3.connect(
            str(path) if path is not None else ":memory:", check_same_thread=False
        )
        try:
            self._connection.executescript(
                """
                PRAGMA journal_mode = DELETE;
                PRAGMA synchronous = FULL;
                PRAGMA foreign_keys = ON;
                CREATE TABLE events(sequence INTEGER PRIMARY KEY, payload TEXT NOT NULL);
                CREATE TRIGGER reject_update BEFORE UPDATE ON events
                    BEGIN SELECT RAISE(ABORT, 'append only'); END;
                CREATE TRIGGER reject_delete BEFORE DELETE ON events
                    BEGIN SELECT RAISE(ABORT, 'append only'); END;
                """
            )
        except sqlite3.Error:
            self._connection.close()
            raise

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc: object) -> None:
        with self._lock:
            self._connection.close()

    def record(self, event: Event) -> int:
        with self._lock:
            try:
                with self._connection:
                    cursor = self._connection.execute(
                        "INSERT INTO events(payload) VALUES (?)", (event.model_dump_json(),)
                    )
                assert cursor.lastrowid is not None
                return cursor.lastrowid
            except sqlite3.Error:
                raise AuditError("audit append unavailable") from None

    def entries(self) -> tuple[Entry, ...]:
        with self._lock:
            return self._read(self._connection)

    @classmethod
    def recover(cls, path: Path) -> tuple[Entry, ...]:
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as connection:
            return cls._read(connection)

    @staticmethod
    def _read(connection: sqlite3.Connection) -> tuple[Entry, ...]:
        return tuple(
            Entry(sequence=sequence, event=Event.model_validate_json(payload))
            for sequence, payload in connection.execute(
                "SELECT sequence, payload FROM events ORDER BY sequence"
            )
        )


class Manifest(Record):
    run_id: UUID
    count: int
    digest: str


def seal(run_id: UUID, entries: Iterable[Entry]) -> Manifest:
    digest = sha256()
    count = 0
    for count, entry in enumerate(entries, start=1):
        if entry.sequence != count or entry.event.run_id != run_id:
            raise ValueError("sequence or run mismatch")
        digest.update(entry.model_dump_json().encode("utf-8") + b"\n")
    return Manifest(run_id=run_id, count=count, digest=digest.hexdigest())


def verify(manifest: Manifest, entries: Iterable[Entry]) -> bool:
    try:
        return seal(manifest.run_id, entries) == manifest
    except ValueError:
        return False
