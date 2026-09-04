"""
services/reminders.py — Background Timers and Reminders for Jarvis
"""

import threading
import time
import json
import os
import re
from datetime import datetime, timedelta

REMINDERS_FILE = "memory/reminders.json"
_lock = threading.RLock()
_reminders = []
_speak_callback = None

def set_speak_callback(callback):
    global _speak_callback
    _speak_callback = callback


def _load_reminders():
    global _reminders
    with _lock:
        if os.path.exists(REMINDERS_FILE):
            try:
                with open(REMINDERS_FILE, "r", encoding="utf-8") as f:
                    _reminders = json.load(f)
            except Exception:
                _reminders = []


def _save_reminders():
    with _lock:
        os.makedirs(os.path.dirname(REMINDERS_FILE), exist_ok=True)
        temp_file = REMINDERS_FILE + ".tmp"
        try:
            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(_reminders, f, indent=4, ensure_ascii=False)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp_file, REMINDERS_FILE)
        except Exception:
            if os.path.exists(temp_file):
                try:
                    os.remove(temp_file)
                except Exception:
                    pass


def _reminder_loop():
    """Background thread checking active timers and reminders every second."""
    global _reminders
    _load_reminders()

    while True:
        now = datetime.now()
        due = []

        with _lock:
            remaining = []
            for r in _reminders:
                target_dt = datetime.strptime(r["target_time"], "%Y-%m-%d %H:%M:%S")
                if now >= target_dt:
                    due.append(r)
                else:
                    remaining.append(r)
            if due:
                _reminders = remaining
                _save_reminders()

        for d in due:
            msg = d.get("message", "Timer finished!")
            print(f"\n[ALARM / REMINDER TRIGGERED]: {msg}")
            if _speak_callback:
                _speak_callback(f"Pardon the interruption Sir: Reminder: {msg}")

        time.sleep(1)


# Start watcher daemon
threading.Thread(target=_reminder_loop, daemon=True).start()


def add_timer(seconds: int, message: str = "Timer") -> str:
    target_dt = datetime.now() + timedelta(seconds=seconds)
    target_str = target_dt.strftime("%Y-%m-%d %H:%M:%S")

    with _lock:
        _reminders.append({
            "target_time": target_str,
            "message": message,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        _save_reminders()

    minutes = seconds // 60
    secs = seconds % 60
    time_desc = f"{minutes} minutes " if minutes else ""
    time_desc += f"{secs} seconds" if secs else ""
    return f"Timer set for {time_desc.strip()} from now, Sir."


def add_reminder(time_text: str, message: str) -> str:
    """
    Parses natural times like '8 PM', '10:30 AM', 'in 20 minutes'.
    """
    now = datetime.now()
    clean_time = time_text.lower().strip()

    # Case 1: "in X minutes / hours"
    rel_match = re.search(r"in (\d+)\s*(min|minute|hour|hr|second|sec)", clean_time)
    if rel_match:
        val = int(rel_match.group(1))
        unit = rel_match.group(2)
        if "min" in unit:
            return add_timer(val * 60, message)
        elif "hour" in unit or "hr" in unit:
            return add_timer(val * 3600, message)
        elif "sec" in unit:
            return add_timer(val, message)

    # Case 2: Clock time e.g. "8 PM", "20:00", "7:30 AM"
    for fmt in ["%I:%M %p", "%I %p", "%H:%M"]:
        try:
            parsed = datetime.strptime(clean_time.upper(), fmt)
            target = now.replace(hour=parsed.hour, minute=parsed.minute, second=0, microsecond=0)
            if target <= now:
                # If time already passed today, set for tomorrow
                target += timedelta(days=1)
            
            with _lock:
                _reminders.append({
                    "target_time": target.strftime("%Y-%m-%d %H:%M:%S"),
                    "message": message,
                    "created_at": now.strftime("%Y-%m-%d %H:%M:%S")
                })
                _save_reminders()

            return f"I have set a reminder for {target.strftime('%I:%M %p')} to {message}, Sir."
        except ValueError:
            continue

    # Fallback to default 10 min
    return add_timer(600, message)


def list_reminders() -> str:
    _load_reminders()
    if not _reminders:
        return "You have no active reminders or timers, Sir."
    
    lines = [f"{r['message']} at {r['target_time']}" for r in _reminders]
    return f"You have {len(_reminders)} active reminders: {', '.join(lines)}, Sir."
