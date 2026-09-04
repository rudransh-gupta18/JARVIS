"""
agent.py — Hardened Jarvis Computer Agent
Uses LLaVA (vision model) to see the screen and pyautogui to control the PC.
Includes prompt injection defense, clipboard preservation, wall-clock limits, and audit logging.

SAFETY: Move mouse to top-left corner of screen to immediately abort any action.
"""

import pyautogui
import PIL.Image
import io
import base64
import re
from services import daily_context as daily_ctx
import json
import requests
import subprocess
import os
import re
from datetime import datetime
import time

# ─────────────────────────────────────────────
# Safety & Setup
# ─────────────────────────────────────────────

pyautogui.FAILSAFE = True   # Move mouse to top-left corner to abort instantly
pyautogui.PAUSE = 0.3       # Pause between every action for stability

SCREEN_W, SCREEN_H = pyautogui.size()
MAX_STEPS = 20              # Max actions per task
MAX_TASK_SECONDS = 90       # 90-second wall-clock safety cap

# Strict Allowlist of safe shell command verbs
SAFE_COMMAND_VERBS = {
    "mkdir", "dir", "echo", "type", "start", "curl",
    "cd", "python", "pip", "where", "hostname", "ipconfig", "whoami"
}

# Dangerous shell chaining characters
FORBIDDEN_OPERATORS = [";", "&&", "||", "|", "`", "$(", "${", "\n"]

MAX_LOG_SIZE_BYTES = 2 * 1024 * 1024  # 2 MB log rotation cap


def _log_agent_event(message: str):
    """Appends step history to disk logs with automatic 2MB file rotation."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    os.makedirs("logs", exist_ok=True)
    log_file = "logs/agent.log"

    try:
        # Check for rotation
        if os.path.exists(log_file) and os.path.getsize(log_file) > MAX_LOG_SIZE_BYTES:
            backup_file = "logs/agent.log.1"
            if os.path.exists(backup_file):
                os.remove(backup_file)
            os.rename(log_file, backup_file)

        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"[{timestamp}] {message}\n")
    except Exception:
        pass


def is_command_safe(cmd: str) -> tuple[bool, str]:
    """
    Validates that a shell command complies with the safe verb allowlist
    and contains no shell chaining / subshell execution tricks.
    """
    clean_cmd = cmd.strip()
    if not clean_cmd:
        return False, "Empty command"

    # 1. Block chaining and code injection characters
    for op in FORBIDDEN_OPERATORS:
        if op in clean_cmd:
            return False, f"Forbidden shell operator '{op}' detected in command"

    # 2. Extract leading command verb
    tokens = clean_cmd.split()
    if not tokens:
        return False, "Invalid command structure"

    # Extract the command verb and safely strip a trailing '.exe' if present.
    verb_raw = tokens[0].lower()
    verb = verb_raw[:-4] if verb_raw.endswith('.exe') else verb_raw
    if verb not in SAFE_COMMAND_VERBS:
        return False, f"Command verb '{verb}' is not in the safe allowlist ({', '.join(sorted(SAFE_COMMAND_VERBS))})"

    return True, ""


# ─────────────────────────────────────────────
# Screen capture
# ─────────────────────────────────────────────

def take_screenshot() -> str:
    """Takes a screenshot and returns it as a base64 string for LLaVA."""
    screenshot = pyautogui.screenshot()
    screenshot = screenshot.resize((1280, 720), PIL.Image.LANCZOS)
    buffer = io.BytesIO()
    screenshot.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("utf-8")


# ─────────────────────────────────────────────
# LLaVA vision decision maker
# ─────────────────────────────────────────────

VISION_PROMPT_TEMPLATE = """You are an AI agent controlling a Windows 11 PC.

Your GOAL: "{task}"

Actions already done: {history}

Look at the screenshot carefully. Decide the SINGLE NEXT action to take.

RESPOND ONLY with one JSON object, nothing else:

1. Click:
   {{"action": "click", "x": 0.5, "y": 0.3, "description": "clicking search bar"}}

2. Double Click:
   {{"action": "double_click", "x": 0.5, "y": 0.3, "description": "opening folder"}}

3. Right Click:
   {{"action": "right_click", "x": 0.5, "y": 0.3, "description": "opening context menu"}}

4. Hover / Move:
   {{"action": "hover", "x": 0.5, "y": 0.3, "description": "hovering over menu"}}

5. Drag and Drop:
   {{"action": "drag", "from_x": 0.2, "from_y": 0.3, "to_x": 0.6, "to_y": 0.5, "description": "dragging file to folder"}}

6. Type text:
   {{"action": "type", "text": "Python tutorial", "description": "typing search query"}}

7. Keyboard Key / Shortcut:
   {{"action": "press", "key": "enter", "description": "pressing Enter"}}
   {{"action": "press", "key": "ctrl+s", "description": "saving file"}}
   {{"action": "press", "key": "ctrl+t", "description": "opening new tab"}}
   {{"action": "press", "key": "alt+f4", "description": "closing window"}}

8. Open Application / URL:
   {{"action": "open", "target": "chrome https://youtube.com", "description": "opening YouTube in Chrome"}}

9. Wait for page or app to load:
   {{"action": "wait", "seconds": 3, "description": "waiting for page to load"}}

10. Run Safe Shell command (for creating dirs, checking files):
    {{"action": "run_command", "command": "mkdir C:\\Users\\Projects", "description": "creating directory"}}

11. Scroll:
    {{"action": "scroll", "x": 0.5, "y": 0.5, "direction": "down", "amount": 4, "description": "scrolling down"}}

12. Ask user for clarification:
    {{"action": "ask", "question": "Which file would you like me to select?"}}

13. When fully finished:
    {{"action": "done", "message": "I have completed the task, Sir."}}

RULES:
- x and y are PROPORTIONAL coordinates between 0.0 and 1.0
- Execute ONE action at a time
- Never execute destructive delete commands
- When task is completed, return "done"
"""


def ask_llava(task: str, screenshot_b64: str, history: list) -> dict:
    history_str = " → ".join(history[-5:]) if history else "None yet"

    prompt = VISION_PROMPT_TEMPLATE.format(
        task=task,
        history=history_str
    )

    url = "http://localhost:11434/api/chat"
    payload = {
        "model": "llava:7b",
        "messages": [
            {
                "role": "user",
                "content": prompt,
                "images": [screenshot_b64]
            }
        ],
        "stream": False,
        "options": {"temperature": 0}
    }

    response = requests.post(url, json=payload, timeout=45)
    response.raise_for_status()
    raw = response.json().get("message", {}).get("content", "").strip()

    print(f"[LLaVA decision raw]: {raw[:200]}")
    _log_agent_event(f"Model Decision: {raw[:250]}")

    start = raw.find("{")
    end = raw.rfind("}") + 1
    if start != -1 and end > 0:
        return json.loads(raw[start:end])

    return {"action": "done", "message": "I could not determine the next action, Sir."}


# ─────────────────────────────────────────────
# Hardened Action Executor
# ─────────────────────────────────────────────

def execute_action(action_dict: dict) -> str | None:
    action = action_dict.get("action", "").lower()
    desc = action_dict.get("description", action)
    # Helper to record daily context events
    def _record_ctx(event_type: str, value: str):
        try:
            daily_ctx.update_context({"type": event_type, "value": value})
        except Exception as e:
            _log_agent_event(f"Daily context update failed: {e}")

    # 1. Click
    if action == "click":
        x = int(action_dict["x"] * SCREEN_W)
        y = int(action_dict["y"] * SCREEN_H)
        pyautogui.click(x, y)
        time.sleep(0.5)
        _record_ctx("click", f"{x},{y}")
        return desc

    # 2. Double click
    elif action == "double_click":
        x = int(action_dict["x"] * SCREEN_W)
        y = int(action_dict["y"] * SCREEN_H)
        pyautogui.doubleClick(x, y)
        time.sleep(0.7)
        _record_ctx("double_click", f"{x},{y}")
        return desc

    # 3. Right click
    elif action == "right_click":
        x = int(action_dict["x"] * SCREEN_W)
        y = int(action_dict["y"] * SCREEN_H)
        pyautogui.rightClick(x, y)
        time.sleep(0.5)
        _record_ctx("right_click", f"{x},{y}")
        return desc

    # 4. Hover / Move
    elif action == "hover":
        x = int(action_dict["x"] * SCREEN_W)
        y = int(action_dict["y"] * SCREEN_H)
        pyautogui.moveTo(x, y, duration=0.3)
        _record_ctx("hover", f"{x},{y}")
        return desc

    # 5. Drag & Drop
    elif action == "drag":
        fx = int(action_dict["from_x"] * SCREEN_W)
        fy = int(action_dict["from_y"] * SCREEN_H)
        tx = int(action_dict["to_x"] * SCREEN_W)
        ty = int(action_dict["to_y"] * SCREEN_H)
        pyautogui.moveTo(fx, fy)
        pyautogui.dragTo(tx, ty, duration=0.8, button="left")
        time.sleep(0.5)
        _record_ctx("command", f"drag: {fx},{fy}->{tx},{ty}")
        return desc

    # 6. Type (Preserves User Clipboard)
    elif action == "type":
        text = action_dict.get("text", "")
        import pyperclip
        old_clip = ""
        try:
            old_clip = pyperclip.paste()
        except Exception:
            pass

        pyperclip.copy(text)
        pyautogui.hotkey("ctrl", "v")
        time.sleep(0.4)

        # Restore user clipboard contents
        if old_clip:
            try:
                pyperclip.copy(old_clip)
            except Exception:
                pass
        _record_ctx("command", f"type: {text[:30]}")
        return f"Typed: {text[:60]}"

    # 7. Press / Shortcut
    elif action == "press":
        key = action_dict.get("key", "").lower()
        if "+" in key:
            keys = [k.strip() for k in key.split("+")]
            pyautogui.hotkey(*keys)
        else:
            pyautogui.press(key)
        time.sleep(0.4)
        _record_ctx("command", f"press: {key}")
        return desc

    # 8. Open target (app or URL)
    elif action == "open":
        target = action_dict.get("target", action_dict.get("app", ""))
        subprocess.Popen(f"start {target}", shell=True)
        time.sleep(2.0)
        _record_ctx("app", target)
        return desc

    # 9. Wait
    elif action == "wait":
        seconds = min(10, max(1, action_dict.get("seconds", 2)))
        time.sleep(seconds)
        _record_ctx("command", f"wait: {seconds}s")
        return f"Waited {seconds}s"

    # 10. Run Command (Guarded & Validated)
    elif action == "run_command":
        cmd = action_dict.get("command", "")
        safe, reason = is_command_safe(cmd)
        if not safe:
            _log_agent_event(f"SECURITY ALERT: {reason} -> '{cmd}'")
            return f"Command blocked by safety filter: {reason}"

        res = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
        out = (res.stdout or res.stderr)[:100].strip()
        return f"Executed command. Output: {out}"

    # 11. Scroll
    elif action == "scroll":
        x = int(action_dict.get("x", 0.5) * SCREEN_W)
        y = int(action_dict.get("y", 0.5) * SCREEN_H)
        direction = action_dict.get("direction", "down")
        amount = action_dict.get("amount", 4)
        pyautogui.scroll(-amount if direction == "down" else amount, x=x, y=y)
        time.sleep(0.3)
        _record_ctx("command", f"scroll: {direction}:{amount}")
        return desc

    # 12. Ask user
    elif action == "ask":
        question = action_dict.get('question', 'Can you clarify?')
        _record_ctx("command", f"ask: {question}")
        return f"ASK:{question}"

    # 13. Done
    elif action == "done":
        _record_ctx("command", "done")
        return None

    return f"Unknown action: {action}"


PLANNER_PROMPT = """You are the master task planner for Jarvis on Windows 11.
Break down this user goal into a concise, ordered sequence of 2 to 5 actionable sub-steps.

User Goal: "{task}"

Respond ONLY with a JSON array of step descriptions (no extra text):
[
  "Open target application or website",
  "Perform primary action or content generation",
  "Save or finalize result"
]
"""

def decompose_task_into_plan(task: str) -> list[str]:
    """
    Uses LLaMA 3.1 to decompose an open-ended goal into a structured multi-step plan.
    """
    url = "http://localhost:11434/api/chat"
    payload = {
        "model": "llama3.1",
        "messages": [{"role": "user", "content": PLANNER_PROMPT.format(task=task)}],
        "stream": False,
        "options": {"temperature": 0}
    }
    try:
        res = requests.post(url, json=payload, timeout=15)
        if res.status_code == 200:
            raw = res.json().get("message", {}).get("content", "").strip()
            start = raw.find("[")
            end = raw.rfind("]") + 1
            if start != -1 and end > 0:
                steps = json.loads(raw[start:end])
                if isinstance(steps, list) and steps:
                    return steps
    except Exception as e:
        print(f"[Planner Note] Plan generation fallback: {e}")

    # Fallback to single-goal plan
    return [task]


# ─────────────────────────────────────────────
# Main Plan-Guided Agent Loop
# ─────────────────────────────────────────────

def run_agent(task: str, speak_fn, listen_fn) -> bool:
    """
    Autonomous Hierarchical Computer Agent Loop:
    1. Decomposes task into a verifiable step-by-step plan via LLaMA 3.1.
    2. Guides LLaVA vision execution through each sub-goal.
    3. Enforces failsafes, wall-clock timeout caps, and disk audit logging.
    """
    _log_agent_event(f"TASK INITIATED: '{task}'")

    # Step 1: Decompose task into structured plan
    plan = decompose_task_into_plan(task)
    _log_agent_event(f"GENERATED PLAN ({len(plan)} steps): {plan}")
    print(f"\n[Agent Plan] {len(plan)} Steps:")
    for idx, step_desc in enumerate(plan, 1):
        print(f"  {idx}. {step_desc}")

    if len(plan) <= 6:
        speak_fn("I'm proceeding with the plan.")
    else:
        speak_fn(f"I've formulated a {len(plan)}-step plan. Proceeding with step 1: {plan[0]}.")
    time.sleep(0.1)

    history = []
    start_time = time.time()
    current_plan_index = 0

    # Loop-detection: track repeated identical actions
    last_action_sig = ""
    repeat_count = 0
    MAX_REPEATS = 3   # abort sub-goal if same action fires 3 times in a row

    for step in range(MAX_STEPS):
        elapsed = time.time() - start_time
        if elapsed > MAX_TASK_SECONDS:
            _log_agent_event(f"TASK TIMEOUT: Elapsed {elapsed:.1f}s exceeded {MAX_TASK_SECONDS}s cap")
            speak_fn("Task time limit reached, Sir. Please check your screen.")
            return False

        current_subgoal = plan[current_plan_index] if current_plan_index < len(plan) else task
        print(f"\n[Agent Step {step + 1}/{MAX_STEPS}] Sub-Goal ({current_plan_index + 1}/{len(plan)}): '{current_subgoal}'")

        screenshot_b64 = take_screenshot()
        contextual_task = f"Overall Goal: {task} | CURRENT SUB-GOAL: {current_subgoal}"

        try:
            action = ask_llava(contextual_task, screenshot_b64, history)
        except Exception as e:
            _log_agent_event(f"VISION ERROR: {e}")
            speak_fn(f"Vision error encountered: {str(e)[:80]}")
            return False

        print(f"[Agent Decision]: {action}")

        # ── Loop detection: detect repeated identical actions ──
        action_sig = f"{action.get('action')}:{action.get('x', '')}:{action.get('y', '')}:{action.get('text', '')}"
        if action_sig == last_action_sig:
            repeat_count += 1
        else:
            repeat_count = 0
            last_action_sig = action_sig

        if repeat_count >= MAX_REPEATS:
            _log_agent_event(f"LOOP DETECTED: Action '{action_sig}' repeated {repeat_count} times. Advancing plan step.")
            print(f"[Agent] Stuck-loop detected. Skipping to next plan step.")
            history.append(f"Loop detected on step '{current_subgoal}' — skipping forward.")
            repeat_count = 0
            last_action_sig = ""
            current_plan_index += 1
            if current_plan_index >= len(plan):
                speak_fn("I seem to be stuck, Sir. Please check your screen.")
                return False
            speak_fn(f"Moving on to: {plan[current_plan_index]}.")
            time.sleep(0.5)
            continue

        # ── Check for sub-goal progression or final completion ──
        if action.get("action") == "done":
            current_plan_index += 1
            if current_plan_index < len(plan):
                next_step_desc = plan[current_plan_index]
                print(f"[Agent Sub-Goal Complete] Advancing to step {current_plan_index + 1}: {next_step_desc}")
                history.append(f"Completed step {current_plan_index}: {current_subgoal}")
                speak_fn(f"Step {current_plan_index} complete. Now: {next_step_desc}.")
                repeat_count = 0
                last_action_sig = ""
                time.sleep(0.1)
                continue
            else:
                msg = action.get("message", "Task successfully completed, Sir.")
                _log_agent_event(f"TASK COMPLETED: {msg}")
                speak_fn(msg)
                return True

        try:
            result = execute_action(action)
        except pyautogui.FailSafeException:
            _log_agent_event("EMERGENCY FAIL-SAFE TRIGGERED (Mouse to corner)")
            speak_fn("Emergency stop triggered. Mouse moved to corner.")
            return False
        except Exception as e:
            _log_agent_event(f"ACTION FAILED: {e}")
            speak_fn(f"Action failed: {str(e)[:80]}")
            history.append(f"Step {step+1} failed: {str(e)[:60]}")
            continue

        if result and result.startswith("ASK:"):
            question = result[4:]
            speak_fn(question)
            user_answer = listen_fn()
            if user_answer:
                task = f"{task}. User clarified: {user_answer}"
                history.append(f"Asked: {question}. User said: {user_answer}")
            continue

        if result:
            history.append(result)
            _log_agent_event(f"Step {step+1} executed: {result}")
            if step % 3 == 0:
                speak_fn(result)

    _log_agent_event("STEP LIMIT REACHED")
    speak_fn("I've reached the step limit, Sir. Please check your screen.")
    return False
