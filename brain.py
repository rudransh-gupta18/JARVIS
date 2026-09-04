import requests
import json
import threading
from config import PERSONALITY
from memory import format_memory_for_prompt, add_memory, get_memory, CATEGORIES, update_task_progress
from computer import execute_action
from router import fast_route

# ─────────────────────────────────────────────
# Intent detection prompt (Fallback for LLM)
# ─────────────────────────────────────────────

INTENT_PROMPT = """You are an intent classifier for a personal AI assistant called Jarvis running on Windows.

Classify the user's message into ONE of these categories:

1. COMPUTER_ACTION — a simple, single instant computer command (only 1 action like open 1 app, volume, screenshot)
2. AGENT_TASK — any multi-step task, compound instruction ("open X and do Y"), searching, playing a video/song, creating files, or interacting with web pages
3. CHAT — a question or conversation

COMPUTER_ACTION examples: "what time is it", "open chrome", "volume up", "take screenshot", "lock screen"
AGENT_TASK examples: "open youtube and start any random video", "search for Python tutorials on YouTube",
                     "write an email to my professor", "create a folder on desktop", "open Word and write a letter",
                     "download this file", "open chrome and search news"
CHAT examples: "what is a black hole", "tell me about IPL", "how are you"

If COMPUTER_ACTION:
{"type": "computer_action", "action": "<action>", "params": {}}

Available instant actions:
- get_time, get_date
- open_app → {"app": "<name>"}
- volume_up, volume_down, mute, get_volume
- screenshot, lock_screen, shutdown, cancel_shutdown, restart, sleep

If AGENT_TASK:
{"type": "agent_task", "task": "<the full task description in detail>"}

If CHAT:
{"type": "chat"}

Do NOT add any explanation. ONLY return the JSON object.
User message: """


def _build_system_prompt() -> str:
    """Combines personality + semantic memory + task memory into system prompt."""
    memory_block = format_memory_for_prompt()
    return f"{PERSONALITY}\n\n{memory_block}"


# Initialize conversation history with system prompt (memory injected on first call)
conversation_history = []

def _init_history():
    global conversation_history
    conversation_history = [
        {"role": "system", "content": _build_system_prompt()}
    ]

_init_history()


# ─────────────────────────────────────────────
# Background memory extractor (Facts & Project Tasks)
# ─────────────────────────────────────────────

def _extract_and_save_memories(user_msg: str, assistant_msg: str):
    """
    Ask the LLM in the background to extract:
    1. New personal facts about the user.
    2. Any ongoing project or task mentioned (name, last action, next step).
    """
    extraction_prompt = f"""You are a memory extraction assistant for a personal AI called Jarvis.
Analyse this conversation snippet and extract:
1. NEW personal facts about the user.
2. Any ONGOING PROJECT / TASK the user is working on.

User said: "{user_msg}"
Jarvis said: "{assistant_msg}"

Existing fact categories: {CATEGORIES}

Respond ONLY with a JSON object like:
{{
  "facts": [
    {{"category": "personal", "key": "favourite_sport", "value": "cricket"}}
  ],
  "task": {{"name": "SIH Project", "last_action": "Completed registration", "next_step": "Build prototype"}}
}}
(If no task is mentioned, set "task": null. If no new facts, set "facts": []).
"""

    url = "http://localhost:11434/api/chat"
    payload = {
        "model": "llama3.2:3b",
        "messages": [{"role": "user", "content": extraction_prompt}],
        "stream": False,
        "options": {"temperature": 0, "num_predict": 120}
    }

    try:
        response = requests.post(url, json=payload, timeout=18)
        response.raise_for_status()
        raw = response.json().get("message", {}).get("content", "").strip()

        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start == -1 or end == 0:
            return

        data = json.loads(raw[start:end])
        changed = False

        for fact in data.get("facts", []):
            cat = fact.get("category", "notes")
            key = fact.get("key", "note")
            val = fact.get("value", "")
            if val:
                add_memory(cat, key, val)
                changed = True

        task = data.get("task")
        if task and isinstance(task, dict) and task.get("name"):
            update_task_progress(
                task["name"],
                task.get("last_action", ""),
                task.get("next_step", ""),
                task["name"]
            )
            changed = True

        # Refresh the system prompt with the latest memory
        if changed:
            _refresh_system_prompt()

    except Exception as e:
        print(f"[Memory extractor error] {e}")


def _refresh_system_prompt():
    """Update the system message in conversation history with latest memory."""
    global conversation_history
    new_system = _build_system_prompt()
    if conversation_history and conversation_history[0]["role"] == "system":
        conversation_history[0]["content"] = new_system


# ─────────────────────────────────────────────
# Hybrid Intent Detection
# ─────────────────────────────────────────────

def detect_intent(question: str) -> dict:
    """
    Tier 1-4: 0ms Regex Pattern Router for instant commands and services.
    Tier 5-6: LLM Classifier Fallback for complex tasks or conversation.
    """
    # 1. Instant 0ms match
    fast_match = fast_route(question)
    if fast_match:
        return fast_match

    # 2. Fast LLM fallback via lightweight llama3.2:3b
    url = "http://localhost:11434/api/chat"
    payload = {
        "model": "llama3.2:3b",
        "messages": [{"role": "user", "content": INTENT_PROMPT + question}],
        "stream": False,
        "options": {"temperature": 0, "num_predict": 40}
    }
    try:
        response = requests.post(url, json=payload, timeout=12)
        response.raise_for_status()
        raw = response.json().get("message", {}).get("content", "").strip()
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start != -1 and end > 0:
            return json.loads(raw[start:end])
    except Exception as e:
        print(f"[Intent detection error] {e}")

    return {"type": "chat"}


# ─────────────────────────────────────────────
# Main LLM interface
# ─────────────────────────────────────────────

def ask_ai_stream(question: str, intent: dict = None):
    """
    If intent is not provided, detects intent first.
    If it's a computer action, executes it and yields the result.
    Otherwise, streams a normal chat response from the LLM.
    """
    global conversation_history

    if intent is None:
        intent = detect_intent(question)
    print(f"[Intent] {intent}")

    if intent.get("type") == "computer_action":
        result = execute_action(intent)
        if result:
            conversation_history.append({"role": "user", "content": question})
            conversation_history.append({"role": "assistant", "content": result})
            yield result
            return

    # Normal chat via LLM
    conversation_history.append({"role": "user", "content": question})

    if len(conversation_history) > 21:
        conversation_history = [conversation_history[0]] + conversation_history[-20:]

    url = "http://localhost:11434/api/chat"
    payload = {
        "model": "llama3.1",
        "messages": conversation_history,
        "stream": True
    }

    try:
        response = requests.post(url, json=payload, stream=True)
        response.raise_for_status()

        full_response = ""
        interrupted = False

        try:
            for line in response.iter_lines():
                if line:
                    data = json.loads(line)
                    chunk = data.get("message", {}).get("content", "")
                    full_response += chunk
                    yield chunk
        except GeneratorExit:
            interrupted = True
            raise
        finally:
            if full_response:
                final_text = full_response + (" [Interrupted by user]" if interrupted else "")
                conversation_history.append({"role": "assistant", "content": final_text})

                # Extract and save any new memories in background
                threading.Thread(
                    target=_extract_and_save_memories,
                    args=(question, full_response),
                    daemon=True
                ).start()

    except requests.exceptions.RequestException as e:
        print(f"Error communicating with Ollama: {e}")
        yield "I'm sorry Sir, I am having trouble connecting to my cognitive center."


def ask_ai(question: str) -> str:
    """Non-streaming version."""
    return "".join(ask_ai_stream(question))


if __name__ == "__main__":
    print("Jarvis Brain initialized. Type 'exit' to quit.")
    while True:
        user = input("You: ")
        if user.lower() == "exit":
            break
        print("Jarvis:", end=" ")
        for chunk in ask_ai_stream(user):
            print(chunk, end="", flush=True)
        print()