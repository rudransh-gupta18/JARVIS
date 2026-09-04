import json
import subprocess
import os
import re
import ctypes
import time
import webbrowser
from datetime import datetime
from ctypes import cast, POINTER
import urllib.parse

def _clean_music_query(raw_query: str) -> str:
    """
    Silently sends the raw STT music query through llama3.2 (fast local model)
    to extract the real song / artist name, correcting STT mishearings.
    Returns the cleaned query, or falls back to the raw query if anything fails.
    """
    import requests as _req
    prompt = (
        "You are a voice assistant correcting speech recognition errors for music search. "
        "Correct any misheard or garbled words (e.g. 'hindi spong' -> 'Hindi Songs', 'arijit sing' -> 'Arijit Singh') "
        "and extract only the clean song title, artist name, or music genre. "
        "Return ONLY the clean search text, no extra words, no quotes, no explanation.\n"
        f"Voice input: \"{raw_query}\""
    )
    try:
        res = _req.post(
            "http://localhost:11434/api/chat",
            json={
                "model": "llama3.2:3b",          # smaller / faster model
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
                "options": {"temperature": 0, "num_predict": 30}
            },
            timeout=4                          # hard 4-second cap
        )
        if res.status_code == 200:
            cleaned = res.json().get("message", {}).get("content", "").strip()
            # Sanity check: must be shorter than original and not empty
            if cleaned and len(cleaned) < len(raw_query) * 2:
                print(f"[MusicQuery] '{raw_query}' -> '{cleaned}'")
                return cleaned
    except Exception as e:
        print(f"[MusicQuery] Cleanup skipped: {e}")
    return raw_query   # fallback to original if anything goes wrong


def _auto_trigger_play():
    """Background helper that waits for search page to load and triggers playback."""
    try:
        import pyautogui
        time.sleep(2.2)
        pyautogui.press('enter')
        time.sleep(0.6)
        pyautogui.press('space')
    except Exception:
        pass


def play_spotify(query: str) -> str:
    """Launch Spotify cleanly with query and trigger auto-play without duplicate tabs."""
    import threading
    clean_query = _clean_music_query(query)

    # Launch desktop app directly with search URI
    launched_desktop = False
    try:
        res = subprocess.run(f'start spotify:search:"{clean_query}"', shell=True, capture_output=True)
        if res.returncode == 0:
            launched_desktop = True
    except Exception:
        pass

    # If desktop app is not present or failed, fall back to single web tab
    if not launched_desktop:
        url = f"https://open.spotify.com/search/{urllib.parse.quote(clean_query)}"
        webbrowser.open(url)

    # Trigger playback after app load
    threading.Thread(target=_auto_trigger_play, daemon=True).start()
    return f"Playing {clean_query} on Spotify, Sir."


def play_youtube(query: str) -> str:
    """Launch YouTube search with auto-play trigger."""
    import threading
    clean_query = _clean_music_query(query)
    url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(clean_query)}"
    webbrowser.open(url)
    threading.Thread(target=_auto_trigger_play, daemon=True).start()
    return f"Playing {clean_query} on YouTube, Sir."


# ─────────────────────────────────────────────
# Time & Date
# ─────────────────────────────────────────────

def get_time() -> str:
    now = datetime.now()
    return now.strftime("It is %I:%M %p, Sir.")

def get_date() -> str:
    now = datetime.now()
    return now.strftime("Today is %A, %d %B %Y, Sir.")

# ─────────────────────────────────────────────
# App Launcher
# ─────────────────────────────────────────────

# Common app and website name aliases
APP_MAP = {
    # Desktop Apps
    "vs code": "code",
    "vscode": "code",
    "visual studio code": "code",
    "notepad": "notepad",
    "chrome": "chrome",
    "google chrome": "chrome",
    "spotify": "spotify",
    "whatsapp": "whatsapp",
    "discord": "discord",
    "file explorer": "explorer",
    "explorer": "explorer",
    "calculator": "calc",
    "calc": "calc",
    "task manager": "taskmgr",
    "paint": "mspaint",
    "word": "winword",
    "excel": "excel",
    "powerpoint": "powerpnt",
    "camera": "microsoft.windows.camera:",
    "settings": "ms-settings:",
    # Websites
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "gmail": "https://mail.google.com",
    "mail": "https://mail.google.com",
    "email": "https://mail.google.com",
    "github": "https://github.com",
    "reddit": "https://www.reddit.com",
    "chatgpt": "https://chatgpt.com",
    "netflix": "https://www.netflix.com",
    "instagram": "https://www.instagram.com",
    "twitter": "https://twitter.com",
    "x": "https://x.com",
    "youtube music": "https://music.youtube.com",
    "music": "spotify",
    "song": "spotify",
}

def open_app(app_name: str) -> str:
    name_lower = app_name.lower().strip()
    clean_name = re.sub(r"^(?:my|the|a|an)\s+", "", name_lower).strip()
    
    # 1. Check known aliases (with or without stop words)
    target = APP_MAP.get(name_lower, APP_MAP.get(clean_name, clean_name))

    try:
        if target.startswith("http://") or target.startswith("https://"):
            webbrowser.open(target)
            return f"Opening {clean_name} in your browser, Sir."
        elif target.endswith(":"):
            os.startfile(target)
            return f"Opening {clean_name}, Sir."
        else:
            # Try launching app directly or via Windows start command
            subprocess.Popen(f"start {target}", shell=True)
            return f"Opening {clean_name}, Sir."
    except Exception as e:
        return f"I couldn't open {app_name}, Sir. Error: {e}"

# ─────────────────────────────────────────────
# Volume Control
# ─────────────────────────────────────────────

def _get_volume_interface():
    try:
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
        devices = AudioUtilities.GetSpeakers()
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        volume = cast(interface, POINTER(IAudioEndpointVolume))
        return volume
    except Exception:
        return None

def volume_up() -> str:
    vol = _get_volume_interface()
    if vol:
        current = vol.GetMasterVolumeLevelScalar()
        vol.SetMasterVolumeLevelScalar(min(1.0, current + 0.1), None)
        return f"Volume increased to {int(min(1.0, current + 0.1) * 100)}%, Sir."
    # Fallback: use keyboard shortcut via PowerShell
    subprocess.run(["powershell", "-c",
        "(New-Object -ComObject WScript.Shell).SendKeys([char]175)"], shell=True)
    return "Volume increased, Sir."

def volume_down() -> str:
    vol = _get_volume_interface()
    if vol:
        current = vol.GetMasterVolumeLevelScalar()
        vol.SetMasterVolumeLevelScalar(max(0.0, current - 0.1), None)
        return f"Volume decreased to {int(max(0.0, current - 0.1) * 100)}%, Sir."
    subprocess.run(["powershell", "-c",
        "(New-Object -ComObject WScript.Shell).SendKeys([char]174)"], shell=True)
    return "Volume decreased, Sir."

def mute_volume() -> str:
    subprocess.run(["powershell", "-c",
        "(New-Object -ComObject WScript.Shell).SendKeys([char]173)"], shell=True)
    return "Toggled mute, Sir."

def get_volume() -> str:
    vol = _get_volume_interface()
    if vol:
        current = vol.GetMasterVolumeLevelScalar()
        return f"Volume is at {int(current * 100)}%, Sir."
    return "I couldn't read the volume level, Sir."

# ─────────────────────────────────────────────
# System Actions
# ─────────────────────────────────────────────

def take_screenshot() -> str:
    try:
        import pyautogui
        filename = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        path = os.path.join(os.path.expanduser("~"), "Desktop", filename)
        pyautogui.screenshot(path)
        return f"Screenshot saved to your Desktop as {filename}, Sir."
    except ImportError:
        return "I need pyautogui for screenshots. Run: pip install pyautogui"
    except Exception as e:
        return f"Screenshot failed, Sir. {e}"

def lock_screen() -> str:
    ctypes.windll.user32.LockWorkStation()
    return "Locking the screen, Sir."

_pending_confirmation = None
_pending_confirmation_time = 0
CONFIRMATION_TIMEOUT_SECONDS = 30

def request_shutdown() -> str:
    global _pending_confirmation, _pending_confirmation_time
    _pending_confirmation = "shutdown"
    _pending_confirmation_time = time.time()
    return "Are you sure you want to shut down your PC, Sir? Please confirm by saying 'Yes shutdown' or 'Cancel'."

def request_restart() -> str:
    global _pending_confirmation, _pending_confirmation_time
    _pending_confirmation = "restart"
    _pending_confirmation_time = time.time()
    return "Are you sure you want to restart your PC, Sir? Please confirm by saying 'Yes restart' or 'Cancel'."

def confirm_power_action() -> str:
    global _pending_confirmation, _pending_confirmation_time
    if not _pending_confirmation:
        return "There is no pending shutdown or restart request to confirm, Sir."

    # Check if confirmation has expired
    if time.time() - _pending_confirmation_time > CONFIRMATION_TIMEOUT_SECONDS:
        action = _pending_confirmation
        _pending_confirmation = None
        return f"The confirmation window for {action} has expired, Sir. Please state your command again."

    if _pending_confirmation == "shutdown":
        _pending_confirmation = None
        subprocess.run(["shutdown", "/s", "/t", "10"])
        return "Shutting down in 10 seconds, Sir. Say cancel to abort."
    elif _pending_confirmation == "restart":
        _pending_confirmation = None
        subprocess.run(["shutdown", "/r", "/t", "10"])
        return "Restarting in 10 seconds, Sir. Say cancel to abort."

    _pending_confirmation = None
    return "Action resolved, Sir."

def cancel_shutdown() -> str:
    global _pending_confirmation, _pending_confirmation_time
    _pending_confirmation = None
    _pending_confirmation_time = 0
    subprocess.run(["shutdown", "/a"])
    return "Power action cancelled, Sir."

def sleep_pc() -> str:
    subprocess.run(["rundll32.exe", "powrprof.dll,SetSuspendState", "0", "1", "0"])
    return "Putting the computer to sleep, Sir."

# ─────────────────────────────────────────────
# Action dispatcher
# ─────────────────────────────────────────────

def execute_action(action_json: dict) -> str:
    """
    Takes a parsed action dict from the router or LLM and executes it.
    Returns a spoken response string.
    """
    action = action_json.get("action", "").lower()
    params = action_json.get("params", {})

    if action == "get_time":
        return get_time()
    elif action == "get_date":
        return get_date()
    elif action == "open_app":
        return open_app(params.get("app", ""))
    elif action == "volume_up":
        return volume_up()
    elif action == "volume_down":
        return volume_down()
    elif action == "mute":
        return mute_volume()
    elif action == "get_volume":
        return get_volume()
    elif action == "screenshot":
        return take_screenshot()
    elif action == "lock_screen":
        return lock_screen()
    elif action == "shutdown":
        return request_shutdown()
    elif action == "confirm_shutdown" or action == "confirm_action":
        return confirm_power_action()
    elif action == "cancel_shutdown":
        return cancel_shutdown()
    elif action == "restart":
        return request_restart()
    elif action == "sleep":
        return sleep_pc()
    else:
        return None
