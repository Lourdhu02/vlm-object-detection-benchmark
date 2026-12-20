import hashlib
import json
import sqlite3
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from types import TracebackType
from typing import Any, Self

from boxbench.errors import CacheSchemaError

SCHEMA_VERSION = 1
OK = "ok"

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS requests (
    cache_key TEXT PRIMARY KEY,
    adapter TEXT NOT NULL,
    endpoint_host TEXT NOT NULL,
    model TEXT NOT NULL,
    prompt_text TEXT NOT NULL,
    settings_json TEXT NOT NULL,
    image_sha256 TEXT NOT NULL,
    original_w INTEGER NOT NULL,
    original_h INTEGER NOT NULL,
    sent_w INTEGER NOT NULL,
    sent_h INTEGER NOT NULL,
    resize_rule TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS responses (
    cache_key TEXT NOT NULL REFERENCES requests (cache_key),
    repeat_index INTEGER NOT NULL,
    status TEXT NOT NULL,
    raw_text TEXT,
    model_version_returned TEXT,
    input_tokens INTEGER,
    output_tokens INTEGER,
    reported_cost REAL,
    latency_ms REAL NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT NOT NULL,
    error_message TEXT,
    PRIMARY KEY (cache_key, repeat_index)
);
"""


@dataclass(frozen=True)
class RequestRecord:
    adapter: str
    endpoint_host: str
    model: str
    prompt_text: str
    settings: Mapping[str, Any]
    image_sha256: str
    original_w: int
    original_h: int
    sent_w: int
    sent_h: int
    resize_rule: str | None

    def cache_key(self) -> str:
        canonical = json.dumps(
            {
                "adapter": self.adapter,
                "endpoint_host": self.endpoint_host,
                "model": self.model,
                "prompt_text": self.prompt_text,
                "settings": dict(self.settings),
                "image_sha256": self.image_sha256,
                "sent_size": [self.sent_w, self.sent_h],
                "resize_rule": self.resize_rule,
            },
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class StoredResponse:
    status: str
    raw_text: str | None
    model_version_returned: str | None
    input_tokens: int | None
    output_tokens: int | None
    reported_cost: float | None
    latency_ms: float
    started_at: str
    finished_at: str
    error_message: str | None

    @property
    def ok(self) -> bool:
        return self.status == OK


@dataclass(frozen=True)
class ModelCacheCounts:
    model: str
    requests: int
    ok_responses: int
    failed_responses: int


@dataclass(frozen=True)
class CacheInfo:
    path: Path
    schema_version: int
    created_by: str
    models: tuple[ModelCacheCounts, ...]


RESPONSE_COLUMNS = (
    "status, raw_text, model_version_returned, input_tokens, output_tokens, reported_cost, "
    "latency_ms, started_at, finished_at, error_message"
)


class ResponseCache:
    def __init__(self, path: Path, tool_version: str) -> None:
        self.path = path
        self._connection: sqlite3.Connection | None = None
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self._connection = sqlite3.connect(path)
            self._prepare(tool_version)
        except sqlite3.DatabaseError as error:
            self.close()
            raise CacheSchemaError(f"cache {path} is unreadable: {error}") from error
        except CacheSchemaError:
            self.close()
            raise

    def _prepare(self, tool_version: str) -> None:
        tables = {
            row[0] for row in self._db.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        if "meta" in tables:
            row = self._db.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()
            try:
                found = int(row[0]) if row else None
            except ValueError:
                found = None
            if found is None:
                raise CacheSchemaError(f"cache {self.path} has no readable schema version")
            if found > SCHEMA_VERSION:
                raise CacheSchemaError(
                    f"cache {self.path} uses schema version {found}; this version of boxbench "
                    f"reads version {SCHEMA_VERSION}. Upgrade boxbench or use another --cache."
                )
            if found < SCHEMA_VERSION:
                raise CacheSchemaError(
                    f"cache {self.path} uses schema version {found}, which cannot be migrated"
                )
            return
        if tables:
            raise CacheSchemaError(f"{self.path} is a SQLite file but not a boxbench cache")
        with self._db:
            self._db.executescript(SCHEMA)
            self._db.executemany(
                "INSERT INTO meta (key, value) VALUES (?, ?)",
                [("schema_version", str(SCHEMA_VERSION)), ("created_by", tool_version)],
            )

    @property
    def _db(self) -> sqlite3.Connection:
        if self._connection is None:
            raise RuntimeError("the response cache is closed")
        return self._connection

    def close(self) -> None:
        if self._connection is not None:
            self._connection.close()
            self._connection = None

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def lookup(self, cache_key: str, repeat_index: int) -> StoredResponse | None:
        row = self._db.execute(
            f"SELECT {RESPONSE_COLUMNS} FROM responses WHERE cache_key = ? AND repeat_index = ?",
            (cache_key, repeat_index),
        ).fetchone()
        return StoredResponse(*row) if row else None

    def store(self, record: RequestRecord, repeat_index: int, response: StoredResponse) -> str:
        cache_key = record.cache_key()
        with self._db:
            self._db.execute(
                "INSERT OR IGNORE INTO requests (cache_key, adapter, endpoint_host, model, "
                "prompt_text, settings_json, image_sha256, original_w, original_h, sent_w, "
                "sent_h, resize_rule, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    cache_key,
                    record.adapter,
                    record.endpoint_host,
                    record.model,
                    record.prompt_text,
                    json.dumps(dict(record.settings), sort_keys=True),
                    record.image_sha256,
                    record.original_w,
                    record.original_h,
                    record.sent_w,
                    record.sent_h,
                    record.resize_rule,
                    datetime.now(UTC).isoformat(timespec="seconds"),
                ),
            )
            self._db.execute(
                f"INSERT OR REPLACE INTO responses (cache_key, repeat_index, {RESPONSE_COLUMNS}) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    cache_key,
                    repeat_index,
                    response.status,
                    response.raw_text,
                    response.model_version_returned,
                    response.input_tokens,
                    response.output_tokens,
                    response.reported_cost,
                    response.latency_ms,
                    response.started_at,
                    response.finished_at,
                    response.error_message,
                ),
            )
        return cache_key

    def info(self) -> CacheInfo:
        meta = dict(self._db.execute("SELECT key, value FROM meta").fetchall())
        rows = self._db.execute(
            "SELECT r.model, COUNT(DISTINCT r.cache_key), "
            "SUM(CASE WHEN s.status = 'ok' THEN 1 ELSE 0 END), "
            "SUM(CASE WHEN s.status IS NOT NULL AND s.status != 'ok' THEN 1 ELSE 0 END) "
            "FROM requests r LEFT JOIN responses s ON s.cache_key = r.cache_key "
            "GROUP BY r.model ORDER BY r.model"
        ).fetchall()
        return CacheInfo(
            path=self.path,
            schema_version=int(meta.get("schema_version", SCHEMA_VERSION)),
            created_by=str(meta.get("created_by", "unknown")),
            models=tuple(
                ModelCacheCounts(str(model), int(requests), int(ok or 0), int(failed or 0))
                for model, requests, ok, failed in rows
            ),
        )
