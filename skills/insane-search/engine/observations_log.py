"""Append-only operational observations for profile tuning.

Route learning remains exclusively in ``learning.py``. This module only
records outcomes to ``~/.insane_search/observations/fetch-YYYY-MM-DD.jsonl`` so repeated
cross-site evidence can be reviewed before changing WAF profiles.

Env override: ``INSANE_OBSERVATIONS_DIR``. Logs live outside the plugin folder so a
plugin update (cache replacement) keeps them and the installed copy stays identical
to the release. Logs left in the old in-plugin ``observations/`` are copied over once.
Logging is best-effort and never changes a fetch outcome.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from urllib.parse import urlparse

from .url_masking import mask_url

_SKILL_DIR = Path(__file__).resolve().parent.parent


_LEGACY_DIR = _SKILL_DIR / "observations"


def _obs_dir() -> Path:
    override = os.environ.get("INSANE_OBSERVATIONS_DIR")
    return Path(override) if override else Path.home() / ".insane_search" / "observations"


def _adopt_legacy(directory: Path) -> None:
    """Copy logs written by older versions into the plugin folder (never deletes, never overwrites)."""
    if os.environ.get("INSANE_OBSERVATIONS_DIR") or not _LEGACY_DIR.is_dir():
        return
    for old in _LEGACY_DIR.glob("fetch-*.jsonl"):
        target = directory / old.name
        if not target.exists():
            target.write_bytes(old.read_bytes())


def log_fetch(url: str, result) -> None:
    try:
        trace = getattr(result, "trace", []) or []
        winner = next(
            (a for a in reversed(trace) if getattr(a, "verdict", "") in ("strong_ok", "weak_ok")),
            None,
        )
        entry = {
            "ts": int(time.time()),
            "url": mask_url(url),
            "domain": (urlparse(url).hostname or "").lower(),
            "ok": bool(getattr(result, "ok", False)),
            "verdict": getattr(result, "verdict", ""),
            "profile_used": getattr(result, "profile_used", None),
            "attempts": len(trace),
            "planned_attempts": getattr(result, "planned_attempts", 0),
            "stop_reason": getattr(result, "stop_reason", ""),
        }
        if winner is not None:
            entry["winner"] = {
                "phase": getattr(winner, "phase", ""),
                "executor": getattr(winner, "executor", ""),
                "transform": getattr(winner, "url_transform", ""),
                "impersonate": getattr(winner, "impersonate", None),
                "referer": mask_url(getattr(winner, "referer", "")),
                "status": getattr(winner, "status", 0),
                "body_size": getattr(winner, "body_size", 0),
            }
        directory = _obs_dir()
        if not directory.is_dir():
            directory.mkdir(parents=True, exist_ok=True)
            _adopt_legacy(directory)
        day = time.strftime("%Y-%m-%d", time.gmtime())
        with open(directory / f"fetch-{day}.jsonl", "a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except Exception:
        return
