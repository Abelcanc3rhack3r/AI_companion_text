"""Week 3 — long-term memory vault (tool calling target).

Two functions are registered with the Gemini model as callable tools.
When the model decides it needs to remember or recall something about the
user, it emits a function call; we execute the matching Python function here
and hand the result back to the model.
"""

import json
import os

from paths import app_dir

MEMORY_PATH = os.path.join(app_dir(), "user_memory.json")


def _load() -> dict:
    if not os.path.exists(MEMORY_PATH):
        return {}
    with open(MEMORY_PATH, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}


def _save(memory_dict: dict) -> None:
    with open(MEMORY_PATH, "w", encoding="utf-8") as f:
        json.dump(memory_dict, f, indent=2)


def save_user_memory(key: str, value: str) -> dict:
    """Tool: append a key/value fact about the user to the persistent vault."""
    memory_dict = _load()
    memory_dict[key] = value
    _save(memory_dict)
    return {"status": "saved", "key": key, "value": value}


def recall_user_memory(key: str) -> dict:
    """Tool: look up a previously saved fact about the user by key."""
    memory_dict = _load()
    if key in memory_dict:
        return {"status": "found", "key": key, "value": memory_dict[key]}
    return {"status": "not_found", "key": key}


def all_memory() -> dict:
    return _load()
