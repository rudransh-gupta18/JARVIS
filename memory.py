import json
import os
import threading

MEMORY_FILE = "memory/semantic_memory.json"

# In-memory cache so we don't read disk on every message
_cache = None
_lock = threading.Lock()

# Valid top-level categories
CATEGORIES = ["personal", "preferences", "projects", "career", "important_dates",
               "technology", "studies", "notes"]


# ─────────────────────────────────────────────
# Core read / write
# ─────────────────────────────────────────────

def load_memory() -> dict:
    global _cache
    with _lock:
        if _cache is not None:
            return _cache
        if not os.path.exists(MEMORY_FILE):
            _cache = {cat: {} for cat in CATEGORIES}
            _cache["notes"] = []
            return _cache
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            _cache = json.load(f)
        return _cache


def save_memory(data: dict):
    global _cache
    with _lock:
        _cache = data
        os.makedirs(os.path.dirname(MEMORY_FILE), exist_ok=True)
        with open(MEMORY_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)


# ─────────────────────────────────────────────
# Public helpers
# ─────────────────────────────────────────────

def add_memory(category: str, key: str, value: str):
    """Save a key-value fact under a category."""
    memory = load_memory()
    if category not in memory:
        memory[category] = {}
    if category == "notes":
        if not isinstance(memory["notes"], list):
            memory["notes"] = []
        if value not in memory["notes"]:
            memory["notes"].append(value)
    else:
        memory[category][key] = value
    save_memory(memory)
    print(f"[Memory] Saved → {category}.{key} = {value}")


def get_memory() -> dict:
    return load_memory()


def delete_memory(category: str, key: str) -> bool:
    memory = load_memory()
    if category in memory and key in memory[category]:
        del memory[category][key]
        if not memory[category]:
            del memory[category]
        save_memory(memory)
        return True
    return False


def search_memory(query: str) -> list:
    memory = load_memory()
    results = []
    query_words = query.lower().split()

    def search(data, path=""):
        for key, value in data.items():
            current_path = f"{path} {key}".lower()
            if isinstance(value, dict):
                search(value, current_path)
            elif isinstance(value, list):
                for item in value:
                    if any(word in str(item).lower() for word in query_words):
                        results.append(str(item))
            else:
                text = f"{current_path} {value}".lower()
                if any(word in text for word in query_words):
                    results.append(f"{key}: {value}")

    search(memory)
    return results


def format_memory_for_prompt() -> str:
    """
    Serialize the whole memory into a compact string
    that can be injected into the system prompt.
    """
    memory = load_memory()
    lines = ["[Long-term memory about the user:]"]
    for category, data in memory.items():
        if category == "notes":
            if data:
                lines.append(f"Notes:")
                for note in data:
                    lines.append(f"  - {note}")
        elif isinstance(data, dict) and data:
            lines.append(f"{category.capitalize()}:")
            for k, v in data.items():
                lines.append(f"  - {k}: {v}")
    return "\n".join(lines)