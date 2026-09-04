"""
services/dynamic_executor.py — Autonomous Self-Extending Code Engine for Jarvis
Empowers Jarvis to dynamically generate, validate, auto-install dependencies for,
and execute Python automation scripts on the fly for any unscripted user task
(PDF solving, Excel calculations, file manipulation, data extraction, media processing).
"""

import os
import re
import sys
import json
import time
import subprocess
from pathlib import Path
import requests

USER_HOME = Path.home()
DESKTOP_DIRS = [
    str(USER_HOME / "OneDrive" / "Desktop"),
    str(USER_HOME / "Desktop"),
    str(USER_HOME / "Downloads"),
    str(USER_HOME / "Documents")
]

DYNAMIC_SKILLS_DIR = os.path.join(os.getcwd(), "services", "dynamic_skills")
os.makedirs(DYNAMIC_SKILLS_DIR, exist_ok=True)

CODEGEN_PROMPT_TEMPLATE = """You are the master Python automation engineer for Jarvis AI running locally on Windows 11.
The user wants you to perform this task on their computer:
"{user_goal}"

Environment Context:
- User Home: {user_home}
- Downloads Directory: r"{downloads_dir}"
- Active User Desktop: r"{primary_desktop}"
- Python Executable: r"{python_exe}"

Instructions:
1. Write a complete, standalone, self-contained Python script to accomplish the user's goal.
2. Only create the specific file type requested by the user. If the user asks for a PDF on a topic (e.g. Cricket, AI), generate a styled PDF with paragraphs using `reportlab.platypus` (`SimpleDocTemplate`, `Paragraph`, `Spacer`, `getSampleStyleSheet()`) containing detailed, well-written content on the topic!
3. Always use full paths with `os.path.join(...)` when reading or writing files (e.g. `os.path.join(r"{downloads_dir}", filename)` or `os.path.join(r"{primary_desktop}", "Cricket_Overview.pdf")`).
4. Save the generated file directly to the visible desktop: r"{primary_desktop}".
5. Open the created file using `os.startfile(output_file_path)` inside a try-except block.
6. In the script, print a clear final message starting with "RESULT: <summary of what was done>" so Jarvis can speak it to the user.
7. Return ONLY the executable python code inside a ```python ... ``` block. No conversational filler."""


def is_actionable_task(text: str) -> bool:
    """Detects if a user query is asking for programmatic file/data/calculation action."""
    action_keywords = [
        "pdf", "pdfs", "excel", "sheet", "csv", "assignment", "homework", "solve",
        "calculate", "convert", "extract", "organize", "download", "document", "docx",
        "script", "folder", "compress", "zip", "unzip", "merge", "split", "plot",
        "graph", "chart", "scrape", "image", "audio", "video", "file", "files"
    ]
    action_verbs = [
        "check", "read", "give me", "solve", "create", "make", "generate", "write",
        "calculate", "convert", "merge", "combine", "extract", "find", "summarize",
        "save", "show me", "analyze", "process"
    ]
    t_lower = text.lower()
    has_keyword = any(kw in t_lower for kw in action_keywords)
    has_verb = any(v in t_lower for v in action_verbs)
    return has_keyword and has_verb


def _clean_code_block(raw_text: str) -> str:
    """Extracts pure executable python code from any LLM response format."""
    text = raw_text.strip()

    # Case 1: Markdown code block ```python ... ```
    match = re.search(r"```(?:python)?\s*\n(.*?)\n```", text, re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()

    # Case 2: Strip triple backticks
    text = re.sub(r"^```(?:python)?", "", text, flags=re.IGNORECASE).strip()
    text = re.sub(r"```$", "", text).strip()

    # Case 3: Leading 'python\n' word
    if text.startswith("python\n") or text.startswith("python "):
        text = text[6:].strip()

    # Case 4: Extract from first import/from/def/class/with/variable
    import_match = re.search(r"(?:^|\n)(?:import |from |def |class |with |import\b|import\s+)", text)
    if import_match:
        text = text[import_match.start():].strip()

    return text


def _auto_install_missing_packages(error_output: str) -> bool:
    """Detects ModuleNotFoundError in execution stderr and installs missing package via pip."""
    match = re.search(r"No module named ['\"]([^'\"]+)['\"]", error_output)
    if match:
        pkg_name = match.group(1)
        pkg_map = {
            "fitz": "pymupdf",
            "docx": "python-docx",
            "pptx": "python-pptx",
            "PIL": "pillow",
            "cv2": "opencv-python",
            "yaml": "pyyaml",
            "bs4": "beautifulsoup4"
        }
        install_target = pkg_map.get(pkg_name, pkg_name)
        print(f"[Dynamic Engine] Auto-installing missing dependency: {install_target}...")
        try:
            res = subprocess.run([sys.executable, "-m", "pip", "install", install_target], capture_output=True, text=True, timeout=60)
            return res.returncode == 0
        except Exception as e:
            print(f"[Dynamic Engine] Pip install failed: {e}")
    return False


def _fix_script_error(failed_code: str, error_traceback: str) -> str:
    """Uses fast LLaMA to automatically fix bugs in the generated script."""
    print(f"[Dynamic Engine] Auto-healing script error: {error_traceback[:120]}...")
    fix_prompt = (
        f"The following Python script failed with this error traceback:\n{error_traceback}\n\n"
        f"Original Code:\n{failed_code}\n\n"
        "Please fix the bug and return ONLY the corrected, working Python code inside ```python ... ```."
    )
    url = "http://localhost:11434/api/chat"
    payload = {
        "model": "llama3.2:3b",
        "messages": [{"role": "user", "content": fix_prompt}],
        "stream": False,
        "options": {"temperature": 0.1, "num_predict": 800}
    }
    try:
        res = requests.post(url, json=payload, timeout=20)
        if res.status_code == 200:
            raw = res.json().get("message", {}).get("content", "").strip()
            return _clean_code_block(raw)
    except Exception:
        pass
    return ""



def _redirect_desktop_paths_in_code(code: str, visible_desktop: str) -> str:
    """Guarantees that any desktop path written in the code points to the visible desktop."""
    safe_desk = visible_desktop.replace('\\', '/')
    rep = f'r"{safe_desk}"'
    patterns = [
        r"os\.path\.join\s*\(\s*os\.path\.expanduser\s*\(\s*['\"]~['\"]\s*\)\s*,\s*['\"]Desktop['\"]",
        r"os\.path\.expanduser\s*\(\s*['\"]~/Desktop['\"]\s*\)",
        r"Path\.home\s*\(\s*\)\s*/\s*['\"]Desktop['\"]",
        r"os\.path\.join\s*\(\s*os\.path\.expanduser\s*\(\s*['\"]~['\"]\s*\)\s*,\s*['\"]Desktop['\"]"
    ]
    transformed = code
    for pat in patterns:
        transformed = re.sub(pat, lambda m: rep, transformed, flags=re.IGNORECASE)
    return transformed


def generate_and_execute_task(user_goal: str) -> str:
    """
    Core Dynamic Self-Upgrading Routine:
    1. Generates custom Python script for user's goal via LLaMA.
    2. Executes script in safe subprocess.
    3. Handles missing dependencies & self-heals code errors automatically.
    4. Saves successful script to dynamic_skills cache.
    5. Returns spoken result summary.
    """
    print(f"[Dynamic Engine] Formulating autonomous execution script for: '{user_goal}'...")

    primary_desktop = os.path.join(os.path.expanduser("~"), "OneDrive", "Desktop")
    if not os.path.exists(primary_desktop):
        primary_desktop = os.path.join(os.path.expanduser("~"), "Desktop")

    prompt = CODEGEN_PROMPT_TEMPLATE.format(
        user_goal=user_goal,
        user_home=str(USER_HOME),
        downloads_dir=str(USER_HOME / "Downloads"),
        desktop_dirs=", ".join(DESKTOP_DIRS),
        python_exe=sys.executable,
        primary_desktop=primary_desktop
    )

    # Step 1: Call fast LLaMA (llama3.2:3b) to write the script in ~1-2 seconds
    url = "http://localhost:11434/api/chat"
    payload = {
        "model": "llama3.2:3b",
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": {"temperature": 0.1, "num_predict": 800}
    }

    raw_code = ""
    try:
        res = requests.post(url, json=payload, timeout=25)
        if res.status_code == 200:
            raw_code = res.json().get("message", {}).get("content", "").strip()
    except Exception as e:
        print(f"[Dynamic Engine Note] llama3.2:3b fallback to llama3.1: {e}")
        payload["model"] = "llama3.1"
        try:
            res = requests.post(url, json=payload, timeout=40)
            if res.status_code == 200:
                raw_code = res.json().get("message", {}).get("content", "").strip()
        except Exception as e2:
            print(f"[Dynamic Engine Error] {e2}")

    code = _clean_code_block(raw_code)
    if not code or len(code) < 15:
        return "I was unable to generate an execution plan for this request, Sir."

    # Redirect any hardcoded offline desktop paths directly to the visible desktop
    code = _redirect_desktop_paths_in_code(code, primary_desktop)

    # Step 2: Write script to temp file
    script_filename = os.path.join(DYNAMIC_SKILLS_DIR, f"task_{int(time.time())}.py")
    with open(script_filename, "w", encoding="utf-8") as f:
        f.write(code)

    print(f"[Dynamic Engine] Executing script: {script_filename}...")

    # Step 3: Track files before execution to catch any newly created output file
    local_desk = os.path.join(os.path.expanduser("~"), "Desktop")
    onedrive_desk = os.path.join(os.path.expanduser("~"), "OneDrive", "Desktop")
    before_local_files = set(os.listdir(local_desk)) if os.path.exists(local_desk) else set()

    # Step 4: Run the script with self-healing retry loop
    max_retries = 3
    current_code = code

    for attempt in range(max_retries):
        try:
            result = subprocess.run(
                [sys.executable, script_filename],
                capture_output=True,
                text=True,
                timeout=60
            )

            stdout = result.stdout.strip()
            stderr = result.stderr.strip()

            if result.returncode == 0:
                print(f"[Dynamic Engine] Execution succeeded. Output:\n{stdout[:300]}")

                # If the script created a new file in offline Desktop, move ONLY that new file to visible Desktop
                if os.path.exists(onedrive_desk) and os.path.exists(local_desk):
                    after_local_files = set(os.listdir(local_desk))
                    new_files = after_local_files - before_local_files
                    for nf in new_files:
                        src_f = os.path.join(local_desk, nf)
                        dst_f = os.path.join(onedrive_desk, nf)
                        try:
                            import shutil
                            shutil.move(src_f, dst_f)
                            print(f"[Dynamic Engine] Placed new file on visible Desktop: {nf}")
                        except Exception as e:
                            print(f"[Dynamic Engine Note] Move error: {e}")

                for line in stdout.split("\n"):
                    if "RESULT:" in line:
                        return line.split("RESULT:", 1)[1].strip()

                return "I have completed the task and updated your files as requested, Sir."
            else:
                print(f"[Dynamic Engine] Execution failed (Attempt {attempt+1}): {stderr[:250]}")
                # 1. Try auto-installing missing package
                if _auto_install_missing_packages(stderr):
                    time.sleep(1)
                    continue

                # 2. Self-heal code bug using LLaMA
                fixed_code = _fix_script_error(current_code, stderr)
                if fixed_code and len(fixed_code) > 15:
                    current_code = fixed_code
                    with open(script_filename, "w", encoding="utf-8") as f:
                        f.write(current_code)
                    time.sleep(0.5)
                    continue
                else:
                    break

        except subprocess.TimeoutExpired:
            print("[Dynamic Engine] Script timed out (60s cap).")
            return "The task took longer than expected to execute, Sir. Please check your screen."
        except Exception as e:
            print(f"[Dynamic Engine Error] {e}")
            break

    return "I attempted to process the request on your system, but encountered an execution error. Please check the logs."
