"""
memory.py — Structured Long-Term & Persistent Task Memory Manager for Jarvis
Includes timestamps, key upsert (update/overwrite), deduplication, search, and task tracking.
"""

import json
import os
import threading
from datetime import datetime

MEMORY_FILE = "memory/semantic_memory.json"
TASK_MEMORY_FILE = "memory/task_memory.json"

_cache = None
_task_cache = None
_lock = threading.RLock()

CATEGORIES = [
    "personal", "preferences", "projects", "career",
    "important_dates", "technology", "studies", "notes"
]


def _current_timestamp() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ─────────────────────────────────────────────
# Semantic Memory (Facts & Preferences)
# ─────────────────────────────────────────────

def _normalize_memory(data: dict) -> dict:
    normalized = {}
    for cat in CATEGORIES:
        if cat == "notes":
            raw_notes = data.get("notes", [])
            clean_notes = []
            for n in raw_notes:
                if isinstance(n, dict) and "text" in n:
                    clean_notes.append(n)
                elif isinstance(n, str):
                    clean_notes.append({"text": n, "timestamp": _current_timestamp()})
            normalized["notes"] = clean_notes
        else:
            raw_cat = data.get(cat, {})
            clean_cat = {}
            if isinstance(raw_cat, dict):
                for k, v in raw_cat.items():
                    if isinstance(v, dict) and "value" in v:
                        clean_cat[k] = v
                    else:
                        clean_cat[k] = {"value": str(v), "updated_at": _current_timestamp()}
            normalized[cat] = clean_cat
    return normalized


def load_memory() -> dict:
    global _cache
    with _lock:
        if _cache is not None:
            return _cache
        if not os.path.exists(MEMORY_FILE):
            _cache = _normalize_memory({})
            return _cache
        try:
            with open(MEMORY_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
                _cache = _normalize_memory(raw)
        except Exception as e:
            print(f"[Memory Error] Could not load JSON: {e}")
            _cache = _normalize_memory({})
        return _cache


def save_memory(data: dict):
    global _cache
    with _lock:
        _cache = data
        os.makedirs(os.path.dirname(MEMORY_FILE), exist_ok=True)
        temp_file = MEMORY_FILE + ".tmp"
        try:
            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp_file, MEMORY_FILE)
        except Exception as e:
            print(f"[Memory Write Error] {e}")
            if os.path.exists(temp_file):
                try:
                    os.remove(temp_file)
                except Exception:
                    pass


def add_memory(category: str, key: str, value: str):
    memory = load_memory()
    cat_lower = category.lower().strip()
    key_clean = key.lower().strip().replace(" ", "_")
    val_clean = str(value).strip()

    if not val_clean:
        return

    if cat_lower not in memory:
        cat_lower = "notes" if cat_lower not in CATEGORIES else cat_lower

    if cat_lower == "notes":
        existing_notes = [n.get("text", "").lower() for n in memory["notes"]]
        if val_clean.lower() not in existing_notes:
            memory["notes"].append({
                "text": val_clean,
                "timestamp": _current_timestamp()
            })
            print(f"[Memory] Added Note -> \"{val_clean}\"")
    else:
        is_update = key_clean in memory[cat_lower]
        memory[cat_lower][key_clean] = {
            "value": val_clean,
            "updated_at": _current_timestamp()
        }
        action = "Updated" if is_update else "Saved"
        print(f"[Memory] {action} -> {cat_lower}.{key_clean} = \"{val_clean}\"")

    save_memory(memory)


def get_memory() -> dict:
    return load_memory()


def delete_memory(category: str, key: str) -> bool:
    memory = load_memory()
    cat_lower = category.lower().strip()
    key_clean = key.lower().strip().replace(" ", "_")

    if cat_lower in memory and key_clean in memory[cat_lower]:
        del memory[cat_lower][key_clean]
        save_memory(memory)
        print(f"[Memory] Deleted -> {cat_lower}.{key_clean}")
        return True
    return False


# ─────────────────────────────────────────────
# Persistent Task Memory (Ongoing Projects & Next Steps)
# ─────────────────────────────────────────────

def load_task_memory() -> dict:
    global _task_cache
    with _lock:
        if _task_cache is not None:
            return _task_cache
        if not os.path.exists(TASK_MEMORY_FILE):
            _task_cache = {"active_task": None, "tasks": {}}
            return _task_cache
        try:
            with open(TASK_MEMORY_FILE, "r", encoding="utf-8") as f:
                _task_cache = json.load(f)
        except Exception:
            _task_cache = {"active_task": None, "tasks": {}}
        return _task_cache


def save_task_memory(data: dict):
    global _task_cache
    with _lock:
        _task_cache = data
        os.makedirs(os.path.dirname(TASK_MEMORY_FILE), exist_ok=True)
        temp_file = TASK_MEMORY_FILE + ".tmp"
        try:
            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp_file, TASK_MEMORY_FILE)
        except Exception as e:
            print(f"[Task Memory Write Error] {e}")
            if os.path.exists(temp_file):
                try:
                    os.remove(temp_file)
                except Exception:
                    pass


def update_task_progress(task_name: str, last_action: str = "", next_step: str = "", title: str = ""):
    """Saves or updates ongoing task progress."""
    data = load_task_memory()
    key = task_name.lower().strip().replace(" ", "_")
    
    if key not in data["tasks"]:
        data["tasks"][key] = {
            "title": title or task_name,
            "last_action": last_action,
            "next_step": next_step,
            "updated_at": _current_timestamp()
        }
    else:
        if last_action:
            data["tasks"][key]["last_action"] = last_action
        if next_step:
            data["tasks"][key]["next_step"] = next_step
        if title:
            data["tasks"][key]["title"] = title
        data["tasks"][key]["updated_at"] = _current_timestamp()

    data["active_task"] = key
    save_task_memory(data)
    print(f"[Task Memory] Saved progress for '{key}' -> Last: {last_action} | Next: {next_step}")


def format_tasks_for_prompt() -> str:
    data = load_task_memory()
    tasks = data.get("tasks", {})
    if not tasks:
        return ""

    lines = ["[Ongoing Tasks & Project States:]"]
    for k, t in tasks.items():
        title = t.get("title", k)
        last_a = t.get("last_action", "In progress")
        next_s = t.get("next_step", "None specified")
        ts = t.get("updated_at", "")
        lines.append(f"- Project: {title} (Last worked on: {ts})")
        lines.append(f"  * Last action: {last_a}")
        lines.append(f"  * Next planned step: {next_s}")

    return "\n".join(lines)


def format_memory_for_prompt() -> str:
    memory = load_memory()
    lines = ["[Long-term memory about the user:]"]

    for category, data in memory.items():
        if category == "notes":
            if data:
                lines.append("Notes:")
                for note in data[-8:]:
                    lines.append(f"  - {note.get('text')} (recorded: {note.get('timestamp', '')})")
        elif isinstance(data, dict) and data:
            lines.append(f"{category.capitalize()}:")
            for k, entry in data.items():
                val = entry.get("value", "") if isinstance(entry, dict) else str(entry)
                ts = entry.get("updated_at", "") if isinstance(entry, dict) else ""
                lines.append(f"  - {k}: {val} (last updated: {ts})")

    # Append Task Memory
    task_block = format_tasks_for_prompt()
    if task_block:
        lines.append("\n" + task_block)

    return "\n".join(lines)