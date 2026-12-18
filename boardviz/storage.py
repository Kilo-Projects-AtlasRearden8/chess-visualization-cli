"""Local JSON storage for drill-session progress."""

import json
import os
import time
from pathlib import Path

DEFAULT_DIR = Path(os.environ.get("BOARDVIZ_DATA_DIR", Path.home() / ".local/share" / "boardviz"))
PROGRESS_FILE = DEFAULT_DIR / "progress.json"


def _load(path=PROGRESS_FILE):
    path = Path(path)
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []
    return data if isinstance(data, list) else []


def _save(data, path=PROGRESS_FILE):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def record(kind, fen, question, answer, correct, detail="", path=PROGRESS_FILE):
    """Append one drill result to the local JSON store and return all records."""
    data = _load(path)
    data.append({
        "ts": time.time(),
        "kind": kind,
        "fen": fen,
        "question": question,
        "answer": answer,
        "correct": bool(correct),
        "detail": detail,
    })
    _save(data, path)
    return data


def stats(path=PROGRESS_FILE):
    """Summarize drill records stored at path."""
    data = _load(path)
    total = len(data)
    correct = sum(1 for d in data if d.get("correct"))
    by_kind = {}
    for d in data:
        bucket = by_kind.setdefault(d.get("kind", "unknown"), {"total": 0, "correct": 0})
        bucket["total"] += 1
        if d.get("correct"):
            bucket["correct"] += 1
    for bucket in by_kind.values():
        bucket["accuracy"] = round(100.0 * bucket["correct"] / bucket["total"], 1) if bucket["total"] else 0.0
    return {
        "total": total,
        "correct": correct,
        "accuracy": round(100.0 * correct / total, 1) if total else 0.0,
        "by_kind": by_kind,
    }
