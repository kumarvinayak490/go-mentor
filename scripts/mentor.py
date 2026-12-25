#!/usr/bin/env python3
"""Local, dependency-free Go Mentor tracker. Run from the practice workspace."""

import sys

import argparse
import json
import os
import tempfile
import zipfile
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

from model import build, fingerprint, inventory, require
from views import BEGIN, END, feedback_entry, render, report, section


def safe(root, path):
    require(
        root in path.parents and path.resolve() == path,
        f"Refusing linked or external file {path}",
    )
    require(not path.exists() or path.is_file(), f"Unexpected directory {path}")
    return path


def read(path):
    return path.read_text(encoding="utf-8") if path.exists() else ""


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


@contextmanager
def lock(root):
    # A concurrent session must never overwrite observations from another.
    path = root / ".go-mentor.lock"
    try:
        path.mkdir()
    except FileExistsError:
        raise ValueError(
            "Tracker busy. Check for an interrupted sync before removing the lock."
        ) from None
    try:
        yield
    finally:
        path.rmdir()


def ledger(root):
    p = safe(root, root / "mentoring/evidence.jsonl")
    raw = read(p)
    previous = safe(root, p.parent / "state.json")
    if previous.exists():
        try:
            count = json.loads(read(previous)).get("events", 0)
        except (ValueError, AttributeError):
            count = 0
        require(
            p.exists() and len(raw.splitlines()) >= count,
            "Missing or shortened evidence. Restore it before sync or use an explicit reset.",
        )
    if not p.exists() and any(
        (p.parent / name).is_file()
        for name in (
            "LEARNING_PROGRESS.md",
            "ROADMAP.md",
            "REVISION.md",
            "MISTAKES.md",
            "KNOWLEDGE_MAP.md",
            "LEARNER_PROFILE.md",
        )
    ):
        raise ValueError(
            "Existing records without a ledger. Import them first. No files changed."
        )
    events = []
    for i, line in enumerate(raw.splitlines(), start=1):
        try:
            events.append(json.loads(line))
        except ValueError as ex:
            raise ValueError(
                f"Bad observation at line {i}. Restore the ledger before continuing."
            ) from ex
    return events


def changes(root, events, state):
    folder = root / "mentoring"
    pending = {}
    log = safe(root, folder / "evidence.jsonl")
    old = read(log)
    additions = events[len(old.splitlines()) :]
    if additions or not log.exists():
        prefix = old if not old or old.endswith("\n") else old + "\n"
        pending[log] = prefix + "".join(
            json.dumps(e, ensure_ascii=False) + "\n" for e in additions
        )
    for name, body in render(state, events):
        p = safe(root, folder / name)
        existing = read(p)
        new = section(existing, body) if name.endswith(".md") else body
        if existing != new:
            pending[p] = new
    for key, item in state["targets"].items():
        if "path" not in item:
            continue
        p = safe(root, root / item["path"] / "FEEDBACK.md")
        old = read(p)
        new = old or "# Feedback · " + p.parent.name + "\n"
        reviews = [
            feedback_entry(e)
            for e in events
            if e["target"] == key and e["kind"] == "review"
        ]
        if reviews:
            new = section(new, "\n\n".join(reviews), feedback=True)
        if old != new:
            pending[p] = new
    return pending


def add(events, e, root, today):
    require(isinstance(e, dict), "Supply a JSON object or a list of objects")
    require(
        not any(marker in json.dumps(e) for marker in (BEGIN, END)),
        "Invalid marker in record",
    )
    e.setdefault("date", today)
    if e.get("kind") in ("review", "complete"):
        key = e.get("target")
        paths = inventory(root)
        require(key in paths, "Review needs an existing exercise or project")
        actual = fingerprint(root / paths[key]["path"])
        require(
            e.get("code", actual) == actual,
            "Code changed since the check. Review it again.",
        )
        e["code"] = actual
    if e.get("kind") == "configure" and "goals" not in e and "goal" in e:
        previous = next(
            (v for v in reversed(events) if v.get("kind") == "configure"), {}
        )
        e["goals"] = (
            previous.get("goals", e["goal"])
            if previous.get("goal") == e["goal"]
            else e["goal"]
        )
    for prior in events:
        if prior["id"] == e.get("id"):
            require(e == prior, "Event ID reused with different content")
            return
    events.append(e)


def reset(root, confirm):
    # Never let a broken old ledger decide which files are in scope.
    folder = root / "mentoring"
    safe(root, folder / "state.json")
    items = inventory(root)
    files = [root / t["path"] / "FEEDBACK.md" for t in items.values()]
    files = [p for p in files if p.exists()]
    if folder.exists():
        for p in folder.rglob("*"):
            require(not p.is_symlink(), f"Refusing linked file {p}")
            if p.is_file():
                files.append(p)
    # Only reset our managed learning files. Preserve any unrelated project notes.
    managed = {
        "state.json",
        "evidence.jsonl",
        "LEARNING_PROGRESS.md",
        "ROADMAP.md",
        "MISTAKES.md",
        "REVISION.md",
        "KNOWLEDGE_MAP.md",
        "LEARNER_PROFILE.md",
    }
    files = [
        safe(root, p)
        for p in files
        if folder not in p.parents
        or (p.parent == folder and p.name in managed)
        or (p.parent == folder / "sessions" and p.suffix == ".md")
    ]
    if not confirm:
        return {
            "preview": [str(p.relative_to(root)) for p in files],
            "effect": "Back up these records privately, clear active history, preserve all Go files. Use reset --confirm only on explicit instruction.",
        }
    archive = None
    if files:
        archive = safe(
            root,
            root
            / ".go-mentor-archives"
            / (datetime.now().strftime("%Y%m%d-%H%M%S-%f") + ".zip"),
        )
        archive.parent.mkdir(exist_ok=True, mode=0o700)
        with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as z:
            for p in files:
                z.write(p, p.relative_to(root).as_posix())
        archive.chmod(0o600)
        with zipfile.ZipFile(archive) as z:
            require(
                all(
                    z.read(p.relative_to(root).as_posix()) == p.read_bytes()
                    for p in files
                ),
                "Archive verification failed. Original files kept.",
            )
        for p in files:
            p.unlink()
    return {"private_backup": str(archive.relative_to(root)) if archive else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", type=Path)
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd in ("init", "sync", "validate", "status", "record", "reset"):
        p = sub.add_parser(cmd)
        if cmd in ("init", "reset"):
            p.add_argument("--start", help="Optional exercise number or http/name")
        if cmd == "reset":
            p.add_argument("--confirm", action="store_true")
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    require(
        root.is_dir() and root != Path(root.anchor) and root != Path.home(),
        "Choose a dedicated workspace",
    )
    today = date.today().isoformat()
    extra = {}
    if args.command in ("status", "validate"):
        events = ledger(root)
        state = build(root, events)
        stale = changes(root, events, state)
        extra["stale"] = [str(p.relative_to(root)) for p in stale]
        if args.command == "validate":
            require(not stale, "Run sync to reconcile: " + ", ".join(extra["stale"]))
    else:
        with lock(root):
            start = getattr(args, "start", None)
            if start:
                start = start.zfill(2) if start.isdigit() else start
                require(
                    start in build(root, [])["targets"], f"Unknown start target {start}"
                )
            if args.command == "reset":
                extra = reset(root, args.confirm)
                if not args.confirm:
                    print(json.dumps(extra, indent=2))
                    return
            events = ledger(root)
            if args.command == "record":
                data = json.load(sys.stdin)
                for event in data if isinstance(data, list) else [data]:
                    add(events, event, root, today)
            state = build(root, events)
            if start and state["current"]["target"] != start:
                item = state["targets"][start]
                nxt = (
                    "Read the prompt and propose an approach."
                    if "path" in item
                    else "Create the exercise before practice."
                )
                add(
                    events,
                    dict(
                        id=f"focus-{len(events) + 1}-{start.replace('/', '-')}",
                        target=start,
                        kind="focus",
                        summary="Selected starting point",
                        next=nxt,
                    ),
                    root,
                    today,
                )
                state = build(root, events)
            pending = changes(root, events, state)
            # Commit evidence first. A subsequent sync can rebuild all views after interruption.
            for path, body in pending.items():
                write(path, body)
            require(
                not changes(root, ledger(root), state),
                "Sync incomplete. Check the files and retry.",
            )
            extra["updated"] = [str(p.relative_to(root)) for p in pending]
    print(json.dumps({**report(state, today), **extra}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, zipfile.BadZipFile) as ex:
        sys.exit(f"go-mentor: {ex}")
