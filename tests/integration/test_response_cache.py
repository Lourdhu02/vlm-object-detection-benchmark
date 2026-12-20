import sqlite3
from dataclasses import replace
from pathlib import Path

import pytest

from boxbench.cache.store import (
    SCHEMA_VERSION,
    RequestRecord,
    ResponseCache,
    StoredResponse,
)
from boxbench.errors import CacheSchemaError

RECORD = RequestRecord(
    adapter="openai-compatible",
    endpoint_host="localhost:11434",
    model="qwen3-vl",
    prompt_text="find cat",
    settings={"temperature": 0.0, "max_output_tokens": 512},
    image_sha256="ab" * 32,
    original_w=640,
    original_h=480,
    sent_w=640,
    sent_h=480,
    resize_rule=None,
)

OK_RESPONSE = StoredResponse(
    status="ok",
    raw_text='[{"bbox_2d": [1, 2, 3, 4], "label": "cat"}]',
    model_version_returned="qwen3-vl:8b",
    input_tokens=100,
    output_tokens=20,
    reported_cost=None,
    latency_ms=812.5,
    started_at="2026-12-20T10:00:00+00:00",
    finished_at="2026-12-20T10:00:01+00:00",
    error_message=None,
)


def test_cache_key_is_stable_and_sensitive_to_inputs() -> None:
    assert RECORD.cache_key() == replace(RECORD).cache_key()
    assert len(RECORD.cache_key()) == 64
    assert RECORD.cache_key() != replace(RECORD, prompt_text="find dog").cache_key()
    assert RECORD.cache_key() != replace(RECORD, sent_w=320).cache_key()
    assert RECORD.cache_key() != replace(RECORD, settings={"temperature": 0.2}).cache_key()
    assert RECORD.cache_key() == replace(RECORD, original_w=1).cache_key()


def test_stores_and_reads_responses_by_repeat(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "cache.sqlite"
    with ResponseCache(path, "0.1.0") as cache:
        key = cache.store(RECORD, 0, OK_RESPONSE)
        assert key == RECORD.cache_key()
        assert cache.lookup(key, 0) == OK_RESPONSE
        assert cache.lookup(key, 1) is None
    with ResponseCache(path, "0.2.0") as reopened:
        stored = reopened.lookup(key, 0)
        assert stored is not None
        assert stored.ok
        info = reopened.info()
        assert info.schema_version == SCHEMA_VERSION
        assert info.created_by == "0.1.0"
        assert info.models[0].model == "qwen3-vl"
        assert info.models[0].ok_responses == 1


def test_retry_of_failed_call_replaces_the_row(tmp_path: Path) -> None:
    failed = replace(OK_RESPONSE, status="timeout", raw_text=None, error_message="timed out")
    with ResponseCache(tmp_path / "c.sqlite", "0.1.0") as cache:
        key = cache.store(RECORD, 0, failed)
        assert cache.info().models[0].failed_responses == 1
        cache.store(RECORD, 0, OK_RESPONSE)
        assert cache.lookup(key, 0) == OK_RESPONSE
        counts = cache.info().models[0]
        assert (counts.requests, counts.ok_responses, counts.failed_responses) == (1, 1, 0)


def test_cache_never_holds_api_keys(tmp_path: Path) -> None:
    path = tmp_path / "c.sqlite"
    with ResponseCache(path, "0.1.0") as cache:
        cache.store(RECORD, 0, OK_RESPONSE)
    assert b"sk-" not in path.read_bytes()


def test_newer_schema_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "c.sqlite"
    ResponseCache(path, "0.1.0").close()
    with sqlite3.connect(path) as connection:
        connection.execute("UPDATE meta SET value = '99' WHERE key = 'schema_version'")
    connection.close()
    with pytest.raises(CacheSchemaError, match="schema version 99"):
        ResponseCache(path, "0.1.0")


def test_older_and_missing_schema_versions_are_refused(tmp_path: Path) -> None:
    path = tmp_path / "c.sqlite"
    ResponseCache(path, "0.1.0").close()
    with sqlite3.connect(path) as connection:
        connection.execute("UPDATE meta SET value = '0' WHERE key = 'schema_version'")
    connection.close()
    with pytest.raises(CacheSchemaError, match="cannot be migrated"):
        ResponseCache(path, "0.1.0")
    with sqlite3.connect(path) as connection:
        connection.execute("DELETE FROM meta")
    connection.close()
    with pytest.raises(CacheSchemaError, match="no readable schema version"):
        ResponseCache(path, "0.1.0")


def test_other_sqlite_file_and_garbage_are_refused(tmp_path: Path) -> None:
    other = tmp_path / "other.sqlite"
    with sqlite3.connect(other) as connection:
        connection.execute("CREATE TABLE things (x INTEGER)")
    connection.close()
    with pytest.raises(CacheSchemaError, match="not a boxbench cache"):
        ResponseCache(other, "0.1.0")
    garbage = tmp_path / "garbage.sqlite"
    garbage.write_bytes(b"this is not sqlite at all, just text" * 10)
    with pytest.raises(CacheSchemaError, match="unreadable"):
        ResponseCache(garbage, "0.1.0")


def test_closed_cache_cannot_be_used(tmp_path: Path) -> None:
    cache = ResponseCache(tmp_path / "c.sqlite", "0.1.0")
    cache.close()
    cache.close()
    with pytest.raises(RuntimeError, match="closed"):
        cache.lookup("x", 0)
