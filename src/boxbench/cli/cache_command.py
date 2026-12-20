from __future__ import annotations

import argparse
from pathlib import Path

from boxbench import __version__
from boxbench.cache.store import ResponseCache
from boxbench.cli.console import Console, format_table
from boxbench.cli.inputs import DEFAULT_CACHE
from boxbench.errors import UsageError


def add_cache_parser(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    cache = commands.add_parser("cache", help="inspect the response cache")
    actions = cache.add_subparsers(dest="cache_action", required=True)
    info = actions.add_parser("info", help="show cache location, schema version and counts")
    info.add_argument(
        "--cache",
        type=Path,
        default=DEFAULT_CACHE,
        help=f"SQLite cache (default {DEFAULT_CACHE.as_posix()})",
    )


def cache_command(args: argparse.Namespace, console: Console) -> int:
    if not args.cache.is_file():
        raise UsageError(f"cache not found: {args.cache}")
    with ResponseCache(args.cache, __version__) as cache:
        info = cache.info()
    console.stdout.write(f"cache: {info.path}\n")
    console.stdout.write(f"schema version: {info.schema_version}\n")
    console.stdout.write(f"created by boxbench {info.created_by}\n")
    rows = [
        [item.model, str(item.requests), str(item.ok_responses), str(item.failed_responses)]
        for item in info.models
    ]
    console.stdout.write(format_table(["model", "requests", "ok", "failed"], rows) + "\n")
    return 0
