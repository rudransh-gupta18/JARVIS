import requests
import json
import threading
from config import PERSONALITY
from memory import format_memory_for_prompt, add_memory, get_memory, CATEGORIES


def _build_system_prompt() -> str:
    """Combines the personality + long-term memory into the system prompt."""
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
# Background memory extractor
# ─────────────────────────────────────────────

def _extract_and_save_memories(user_msg: str, assistant_msg: str):
    """
    Ask the LLM in the background to extract any new facts from the exchange
    and save them into long-term memory. Runs in a daemon thread so it
    never blocks the main conversation.
    """
    extraction_prompt = f"""You are a memory extraction assistant for a personal AI called Jarvis.
Analyse this conversation snippet and extract any NEW personal facts about the user worth remembering.

User said: "{user_msg}"
Jarvis said: "{assistant_msg}"

Existing categories: {CATEGORIES}

Respond ONLY with a JSON array (can be empty []) of objects like:
[
  {{"category": "personal", "key": "favourite_sport", "value": "cricket"}},
  {{"category": "notes", "key": "note", "value": "User is preparing for an exam on Monday."}}
]

Rules:
- Only extract clear, factual, personal information about the USER.
- Skip opinions, general knowledge, or things already obvious.
- Skip anything about cricket, football, space, etc. unless it reveals a USER PREFERENCE.
- If nothing new is worth saving, return [].
"""

    url = "http://localhost:11434/api/chat"
    payload = {
        "model": "llama3.1",
        "messages": [{"role": "user", "content": extraction_prompt}],
        "stream": False,
        "options": {"temperature": 0}
    }

    try:
        response = requests.post(url, json=payload, timeout=15)
        response.raise_for_status()
        raw = response.json().get("message", {}).get("content", "").strip()

        # Parse the JSON array from the response
        # Find the first '[' and last ']' to handle cases with extra text
        start = raw.find("[")
        end = raw.rfind("]") + 1
        if start == -1 or end == 0:
            return

        facts = json.loads(raw[start:end])
        for fact in facts:
            cat = fact.get("category", "notes")
            key = fact.get("key", "note")
            val = fact.get("value", "")
            if val:
                add_memory(cat, key, val)

        # Refresh the system prompt with the latest memory
        if facts:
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
# Main LLM interface
# ─────────────────────────────────────────────

def ask_ai_stream(question: str):
    """Sends question to LLM and yields response chunks as they are generated."""
    global conversation_history

    conversation_history.append({"role": "user", "content": question})

    # Keep system prompt + last 20 messages max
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

                # Extract and save any new memories in the background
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