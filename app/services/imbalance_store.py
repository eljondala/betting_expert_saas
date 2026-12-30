from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def save_imbalance_results(results: list[dict[str, Any]], store_path: str | Path | None = None) -> Path:
    path = Path(store_path or "imbalance_results.json")
    payload = []
    if path.exists():
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            payload = []

    payload.extend(results)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def load_recent_imbalance_matches(store_path: str | Path | None = None, limit: int = 10) -> list[dict[str, Any]]:
    path = Path(store_path or "imbalance_results.json")
    if not path.exists():
        return []

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []

    if not isinstance(payload, list):
        return []

    return payload[-limit:] if limit else payload
