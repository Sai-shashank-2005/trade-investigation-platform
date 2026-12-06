#!/usr/bin/env python3
"""Authoritative task-state and structured execution log manager for Trade Sentinel AI."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

VALID_STATES = (
    "PENDING",
    "IN_PROGRESS",
    "TESTING",
    "REPAIRING",
    "REVIEWING",
    "COMPLETED",
    "BLOCKED",
    "FAILED",
)

ROOT_DIR = Path(__file__).resolve().parent.parent
STATE_DIR = ROOT_DIR / ".state"
LOG_DIR = STATE_DIR / "logs"
STATE_FILE = STATE_DIR / "task_state.json"
EVENTS_FILE = LOG_DIR / "events.jsonl"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def ensure_dirs() -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)


def log_event(event_type: str, task_id: str | None, payload: dict[str, Any]) -> None:
    ensure_dirs()
    record = {
        "timestamp": utc_now(),
        "event": event_type,
        "task_id": task_id,
        **payload,
    }
    with EVENTS_FILE.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, sort_keys=True) + "\n")


def load_state() -> dict[str, Any]:
    ensure_dirs()
    if not STATE_FILE.exists():
        return {
            "project": "trade-investigation-platform",
            "orchestrator": "agy",
            "updated_at": utc_now(),
            "tasks": {},
            "runs": {},
            "checkpoints": [],
        }
    return json.loads(STATE_FILE.read_text(encoding="utf-8"))


def save_state(state: dict[str, Any]) -> None:
    ensure_dirs()
    state["updated_at"] = utc_now()
    fd, tmp_path = tempfile.mkstemp(dir=STATE_DIR, prefix=".task_state_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(state, fh, indent=2, sort_keys=True)
            fh.write("\n")
        os.replace(tmp_path, STATE_FILE)
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def cmd_set_task(args: argparse.Namespace) -> int:
    if args.status not in VALID_STATES:
        print(f"Invalid status: {args.status}. Must be one of {VALID_STATES}", file=sys.stderr)
        return 2
    state = load_state()
    prev = state["tasks"].get(args.task_id, {})
    state["tasks"][args.task_id] = {
        "task_id": args.task_id,
        "milestone": args.milestone or prev.get("milestone", ""),
        "status": args.status,
        "summary": args.summary or prev.get("summary", ""),
        "details": json.loads(args.details) if args.details else prev.get("details", {}),
        "updated_at": utc_now(),
        "created_at": prev.get("created_at", utc_now()),
    }
    save_state(state)
    log_event(
        "task_status_changed",
        args.task_id,
        {"status": args.status, "milestone": args.milestone, "summary": args.summary},
    )
    print(json.dumps(state["tasks"][args.task_id], indent=2))
    return 0


def cmd_start_run(args: argparse.Namespace) -> int:
    state = load_state()
    run_entry = {
        "run_id": args.run_id,
        "task_id": args.task_id,
        "command": args.command,
        "tmux_session": args.tmux_session,
        "log_file": args.log_file,
        "pid": args.pid,
        "status": "IN_PROGRESS",
        "attempts": state["runs"].get(args.run_id, {}).get("attempts", 0) + 1,
        "started_at": utc_now(),
        "finished_at": None,
        "exit_code": None,
    }
    state["runs"][args.run_id] = run_entry
    save_state(state)
    log_event("run_started", args.task_id, {"run_id": args.run_id, "tmux_session": args.tmux_session})
    return 0


def cmd_finish_run(args: argparse.Namespace) -> int:
    state = load_state()
    run_entry = state["runs"].get(args.run_id)
    if not run_entry:
        print(f"Unknown run_id: {args.run_id}", file=sys.stderr)
        return 1
    run_entry["status"] = "COMPLETED" if args.exit_code == 0 else "FAILED"
    run_entry["exit_code"] = args.exit_code
    run_entry["finished_at"] = utc_now()
    save_state(state)
    log_event(
        "run_finished",
        run_entry.get("task_id"),
        {"run_id": args.run_id, "exit_code": args.exit_code, "status": run_entry["status"]},
    )
    return 0


def cmd_recover(args: argparse.Namespace) -> int:
    state = load_state()
    interrupted = []
    for run_id, run in state["runs"].items():
        if run.get("status") == "IN_PROGRESS":
            pid = run.get("pid")
            alive = False
            if isinstance(pid, int) and pid > 0:
                try:
                    os.kill(pid, 0)
                    alive = True
                except OSError:
                    alive = False
            if not alive:
                run["status"] = "REPAIRING" if args.mark_recovering else "FAILED"
                run["recovered_at"] = utc_now()
                interrupted.append(run)
                log_event("run_interrupted_detected", run.get("task_id"), {"run_id": run_id})
    if interrupted and args.mark_recovering:
        save_state(state)
    print(json.dumps({"interrupted_runs": interrupted}, indent=2))
    return 0


def cmd_checkpoint(args: argparse.Namespace) -> int:
    state = load_state()
    entry = {
        "milestone": args.milestone,
        "commit": args.commit,
        "message": args.message,
        "timestamp": utc_now(),
    }
    state["checkpoints"].append(entry)
    save_state(state)
    log_event("git_checkpoint", args.milestone, entry)
    return 0


def cmd_status(_args: argparse.Namespace) -> int:
    state = load_state()
    print(json.dumps(state, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Manage Trade Sentinel AI execution state")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_set = sub.add_parser("set-task")
    p_set.add_argument("task_id")
    p_set.add_argument("status")
    p_set.add_argument("--milestone", default="")
    p_set.add_argument("--summary", default="")
    p_set.add_argument("--details", default="")

    p_start = sub.add_parser("start-run")
    p_start.add_argument("run_id")
    p_start.add_argument("--task-id", required=True)
    p_start.add_argument("--command", required=True)
    p_start.add_argument("--tmux-session", default="")
    p_start.add_argument("--log-file", default="")
    p_start.add_argument("--pid", type=int, default=0)

    p_fin = sub.add_parser("finish-run")
    p_fin.add_argument("run_id")
    p_fin.add_argument("--exit-code", type=int, required=True)

    p_rec = sub.add_parser("recover")
    p_rec.add_argument("--mark-recovering", action="store_true")

    p_ckpt = sub.add_parser("checkpoint")
    p_ckpt.add_argument("--milestone", required=True)
    p_ckpt.add_argument("--commit", required=True)
    p_ckpt.add_argument("--message", required=True)

    sub.add_parser("status")

    args = parser.parse_args()
    dispatch = {
        "set-task": cmd_set_task,
        "start-run": cmd_start_run,
        "finish-run": cmd_finish_run,
        "recover": cmd_recover,
        "checkpoint": cmd_checkpoint,
        "status": cmd_status,
    }
    return dispatch[args.cmd](args)


if __name__ == "__main__":
    raise SystemExit(main())
