"""Hard lifetime cap on total Gemini token usage.

This is the abuse/cost guardrail for public exposure: once the app has spent
TOKEN_LIMIT tokens across its entire lifetime (not per-day, not per-user —
ever), it permanently stops calling Gemini and falls back to the offline
Week 1 rule engine. The counter is persisted to disk so it survives restarts
and deploys; the only way to reset it is to delete token_usage.json by hand.
"""

import json
import os
from threading import Lock

from paths import app_dir

USAGE_PATH = os.path.join(app_dir(), "token_usage.json")
TOKEN_LIMIT = 1_000_000

_lock = Lock()


def _load() -> int:
    if not os.path.exists(USAGE_PATH):
        return 0
    with open(USAGE_PATH, "r", encoding="utf-8") as f:
        try:
            return json.load(f).get("total_tokens", 0)
        except json.JSONDecodeError:
            return 0


def _save(total: int) -> None:
    with open(USAGE_PATH, "w", encoding="utf-8") as f:
        json.dump({"total_tokens": total}, f)


def record_usage(tokens: int) -> int:
    """Add tokens spent by one Gemini call to the lifetime counter."""
    if tokens <= 0:
        return _load()
    with _lock:
        total = _load() + tokens
        _save(total)
        return total


def tokens_used() -> int:
    return _load()


def tokens_remaining() -> int:
    return max(0, TOKEN_LIMIT - tokens_used())


def is_exhausted() -> bool:
    return tokens_used() >= TOKEN_LIMIT
