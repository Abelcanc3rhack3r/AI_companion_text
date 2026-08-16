"""Resolves file locations correctly both in normal `python main.py` runs and
inside a PyInstaller-frozen .exe (where read-only bundled assets live in a
temp extraction dir, but writable/user files must live next to the .exe)."""

import os
import sys


def resource_dir() -> str:
    """Read-only bundled assets (static/ html, css, js, images)."""
    if getattr(sys, "frozen", False):
        return sys._MEIPASS  # type: ignore[attr-defined]
    return os.path.dirname(os.path.abspath(__file__))


def app_dir() -> str:
    """Persistent, writable location (.env, user_memory.json) — next to the
    .exe when frozen, so data survives between runs instead of living in a
    temp folder that PyInstaller deletes on exit."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))
