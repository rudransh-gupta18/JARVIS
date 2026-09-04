# services/daily_context.py
"""
Daily context manager for Jarvis AI.
Keeps a lightweight context JSON with recent activity such as
- current project
- last activity
- pending task
- recent apps, commands, files
The file is written atomically using a temporary file.
"""
import json
import os
from datetime import datetime
from threading import RLock

DAILY_CONTEXT_FILE = "memory/daily_context.json"
_lock = RLock()

def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def load_context() -> dict:
    """Load the daily context, creating a default if missing."""
    with _lock:
        if not os.path.exists(DAILY_CONTEXT_FILE):
            default = {
                "current_project": "",
                "last_activity": "",
                "pending_task": "",
                "last_used_apps": [],
                "last_commands": [],
                "last_files": []
            }
            _save_context(default)
            return default
        try:
            with open(DAILY_CONTEXT_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            # Corrupted file – reset
            default = {
                "current_project": "",
                "last_activity": "",
                "pending_task": "",
                "last_used_apps": [],
                "last_commands": [],
                "last_files": []
            }
            _save_context(default)
            return default

def _save_context(data: dict):
    """Write context atomically to disk."""
    os.makedirs(os.path.dirname(DAILY_CONTEXT_FILE), exist_ok=True)
    tmp = DAILY_CONTEXT_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, DAILY_CONTEXT_FILE)

def update_context(event: dict):
    """Update the daily context with a new event.
    Expected keys in *event*:
        type: one of "command", "app", "file", "project", "task", "activity"
        value: string (or list for future extensions)
    The function merges the data, keeping only the most recent 10 entries for list‑type fields.
    """
    ctx = load_context()
    etype = event.get("type")
    val = event.get("value")
    if not etype or val is None:
        return ctx
    if etype == "command":
        ctx.setdefault("last_commands", []).append({"cmd": val, "time": _now()})
        ctx["last_commands"] = ctx["last_commands"][-10:]
    elif etype == "app":
        ctx.setdefault("last_used_apps", []).append({"app": val, "time": _now()})
        ctx["last_used_apps"] = ctx["last_used_apps"][-10:]
    elif etype == "file":
        ctx.setdefault("last_files", []).append({"file": val, "time": _now()})
        ctx["last_files"] = ctx["last_files"][-10:]
    elif etype == "project":
        ctx["current_project"] = val
    elif etype == "task":
        ctx["pending_task"] = val
    elif etype == "activity":
        ctx["last_activity"] = val
    _save_context(ctx)
    return ctx

def query_context() -> dict:
    """Return the current daily context for answering user queries."""
    return load_context()

def format_context_for_speech() -> str:
    """Compact string suitable for TTS responses."""
    ctx = load_context()
    parts = []
    if ctx.get("current_project"):
        parts.append(f"Current project: {ctx['current_project']}")
    if ctx.get("last_activity"):
        parts.append(f"Last activity: {ctx['last_activity']}")
    if ctx.get("pending_task"):
        parts.append(f"Pending task: {ctx['pending_task']}")
    if ctx.get("last_used_apps"):
        apps = ", ".join(a["app"] for a in reversed(ctx["last_used_apps"]))
        parts.append(f"Recent apps: {apps}")
    return ". ".join(parts) if parts else "No recent context available."
