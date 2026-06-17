"""Print compact local OpenAI Codex thread and token usage status.

The tool reads only local Codex state:
- state_*.sqlite for thread metadata
- session_index.jsonl for the human thread name
- the thread rollout JSONL for the latest token_count event
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import sqlite3
import sys
import time
from typing import Any


def human_int(value: int | None) -> str:
    if value is None:
        return "-"
    sign = "-" if value < 0 else ""
    value = abs(value)
    if value >= 1_000_000:
        text = f"{value / 1_000_000:.1f}M"
    elif value >= 1_000:
        text = f"{value / 1_000:.0f}k"
    else:
        text = str(value)
    return sign + text


def pct(numerator: int | None, denominator: int | None) -> str:
    if not numerator or not denominator:
        return "-"
    return f"{round(numerator * 100 / denominator)}%"


def short_text(value: str, limit: int) -> str:
    value = " ".join((value or "").split())
    if len(value) <= limit:
        return value
    if limit <= 1:
        return value[:limit]
    return value[: limit - 1] + "..."


def codex_home() -> pathlib.Path:
    return pathlib.Path(os.environ.get("CODEX_HOME", "~/.codex")).expanduser()


def newest_state_db(home: pathlib.Path) -> pathlib.Path | None:
    candidates = sorted(home.glob("state_*.sqlite"), key=lambda path: path.stat().st_mtime, reverse=True)
    if candidates:
        return candidates[0]
    fallback = home / "state_5.sqlite"
    return fallback if fallback.exists() else None


def load_thread_names(home: pathlib.Path) -> dict[str, str]:
    names: dict[str, str] = {}
    path = home / "session_index.jsonl"
    if not path.exists():
        return names
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            thread_id = row.get("id")
            thread_name = row.get("thread_name")
            if isinstance(thread_id, str) and isinstance(thread_name, str) and thread_name:
                names[thread_id] = thread_name
    return names


def select_thread(
    home: pathlib.Path,
    thread_id: str | None,
    cwd: str | None,
    latest: bool,
) -> dict[str, Any] | None:
    db = newest_state_db(home)
    if not db:
        return None
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        if thread_id:
            row = conn.execute(
                """
                select id, title, tokens_used, model, reasoning_effort, cwd, rollout_path,
                       updated_at_ms
                from threads
                where id = ?
                """,
                (thread_id,),
            ).fetchone()
        elif cwd and not latest:
            row = conn.execute(
                """
                select id, title, tokens_used, model, reasoning_effort, cwd, rollout_path,
                       updated_at_ms
                from threads
                where cwd = ?
                order by updated_at_ms desc
                limit 1
                """,
                (cwd,),
            ).fetchone()
        else:
            row = conn.execute(
                """
                select id, title, tokens_used, model, reasoning_effort, cwd, rollout_path,
                       updated_at_ms
                from threads
                order by updated_at_ms desc
                limit 1
                """
            ).fetchone()
    finally:
        conn.close()
    return dict(row) if row else None


def latest_token_count(rollout_path: str | None, max_scan_bytes: int = 8_000_000) -> dict[str, Any] | None:
    if not rollout_path:
        return None
    path = pathlib.Path(rollout_path)
    if not path.exists():
        return None

    # Scan from the end so large historical rollout files stay cheap to inspect.
    chunk_size = 256 * 1024
    size = path.stat().st_size
    scanned = 0
    buffer = b""
    with path.open("rb") as handle:
        pos = size
        while pos > 0 and scanned < max_scan_bytes:
            read_size = min(chunk_size, pos, max_scan_bytes - scanned)
            pos -= read_size
            handle.seek(pos)
            buffer = handle.read(read_size) + buffer
            scanned += read_size

            lines = buffer.splitlines()
            if pos > 0 and lines:
                buffer = lines[0]
                search_lines = lines[1:]
            else:
                buffer = b""
                search_lines = lines

            for raw in reversed(search_lines):
                if b'"token_count"' not in raw:
                    continue
                try:
                    row = json.loads(raw.decode("utf-8", errors="replace"))
                except json.JSONDecodeError:
                    continue
                payload = row.get("payload") or {}
                if payload.get("type") == "token_count":
                    return payload
    return None


def iso_from_epoch(seconds: int | float | None) -> str:
    if not seconds:
        return "-"
    local = dt.datetime.fromtimestamp(seconds)
    return local.strftime("%H:%M")


def build_status(args: argparse.Namespace) -> dict[str, Any]:
    home = pathlib.Path(args.codex_home).expanduser() if args.codex_home else codex_home()
    cwd = None if args.latest else os.path.abspath(args.cwd or os.getcwd())
    thread = select_thread(home, args.thread_id, cwd, args.latest)
    if not thread:
        return {"error": f"no Codex thread found under {home}"}

    names = load_thread_names(home)
    title = names.get(thread["id"]) or thread.get("title") or thread["id"]
    token_event = latest_token_count(thread.get("rollout_path"))
    info = (token_event or {}).get("info") or {}
    total = info.get("total_token_usage") or {}
    last = info.get("last_token_usage") or {}
    window = info.get("model_context_window")
    limits = (token_event or {}).get("rate_limits") or {}
    primary = limits.get("primary") or {}
    secondary = limits.get("secondary") or {}

    if not total and thread.get("tokens_used"):
        total = {"total_tokens": thread.get("tokens_used")}

    return {
        "thread_id": thread["id"],
        "title": title,
        "title_short": short_text(title, args.title_width),
        "model": thread.get("model") or "-",
        "reasoning_effort": thread.get("reasoning_effort") or "-",
        "cwd": thread.get("cwd") or "-",
        "rollout_path": thread.get("rollout_path"),
        "updated_at_ms": thread.get("updated_at_ms"),
        "total": total,
        "last": last,
        "model_context_window": window,
        "context_used_percent": pct(last.get("total_tokens"), window),
        "cache_hit_percent": pct(total.get("cached_input_tokens"), total.get("input_tokens")),
        "rate_limits": {
            "plan_type": limits.get("plan_type"),
            "primary_used_percent": primary.get("used_percent"),
            "primary_resets_at": primary.get("resets_at"),
            "secondary_used_percent": secondary.get("used_percent"),
            "secondary_resets_at": secondary.get("resets_at"),
        },
    }


def format_compact(status: dict[str, Any]) -> str:
    if "error" in status:
        return f"Codex: {status['error']}"
    total = status["total"]
    last = status["last"]
    limits = status["rate_limits"]
    parts = [
        status["title_short"],
        f"{status['model']} {status['reasoning_effort']}",
        f"tok {human_int(total.get('total_tokens'))}",
        f"in {human_int(total.get('input_tokens'))}",
        f"cache {human_int(total.get('cached_input_tokens'))}/{status['cache_hit_percent']}",
        f"out {human_int(total.get('output_tokens'))}",
        f"rsn {human_int(total.get('reasoning_output_tokens'))}",
        f"ctx {status['context_used_percent']}",
    ]
    if last:
        parts.append(f"last {human_int(last.get('total_tokens'))}")
    if limits.get("primary_used_percent") is not None:
        parts.append(
            f"5h {limits['primary_used_percent']:.0f}% reset {iso_from_epoch(limits.get('primary_resets_at'))}"
        )
    if limits.get("secondary_used_percent") is not None:
        parts.append(
            f"week {limits['secondary_used_percent']:.0f}% reset {iso_from_epoch(limits.get('secondary_resets_at'))}"
        )
    return " | ".join(parts)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex-home", help="Codex home directory, defaults to CODEX_HOME or ~/.codex")
    parser.add_argument("--thread-id", help="Specific Codex thread id")
    parser.add_argument("--cwd", help="Select latest thread for this cwd, defaults to current directory")
    parser.add_argument("--latest", action="store_true", help="Select globally latest updated thread")
    parser.add_argument("--json", action="store_true", help="Print JSON")
    parser.add_argument("--watch", type=float, metavar="SECONDS", help="Refresh continuously")
    parser.add_argument("--title-width", type=int, default=32, help="Maximum displayed title width")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    while True:
        status = build_status(args)
        if args.json:
            print(json.dumps(status, ensure_ascii=False), flush=True)
        else:
            print(format_compact(status), flush=True)
        if not args.watch:
            return 0
        time.sleep(args.watch)


if __name__ == "__main__":
    raise SystemExit(main())
