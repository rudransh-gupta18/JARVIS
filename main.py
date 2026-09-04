import os
import sys
from pathlib import Path

def check_environment():
    # 1. Create logs directory
    Path("logs").mkdir(exist_ok=True)

    # 2. Check Python packages
    try:
        import requests
        import sounddevice
        import openwakeword
        import faster_whisper
        import gtts
        import pygame
        import pyautogui
        import PIL
        import psutil
        import pyperclip
        import edge_tts
    except ImportError as e:
        print(f"\n[CRITICAL ERROR] Missing dependency: {e}")
        print("Please run: pip install requests sounddevice openwakeword faster-whisper gTTS pygame pyautogui pillow psutil pyperclip edge-tts")
        sys.exit(1)

    # 3. Check Ollama Server Health
    import requests
    print("Checking Ollama server connection...")
    try:
        res = requests.get("http://localhost:11434/api/tags", timeout=3)
        if res.status_code == 200:
            models = [m.get("name", "").split(":")[0] for m in res.json().get("models", [])]
            print(f"Ollama server is active. Available models: {', '.join(models)}")
            if "llama3.1" not in models and not any("llama3.1" in m for m in models):
                print("[WARNING] 'llama3.1' model not found. Run: ollama pull llama3.1")
            if "llava" not in models and not any("llava" in m for m in models):
                print("[WARNING] 'llava:7b' vision model not found. Run: ollama pull llava:7b")
        else:
            print(f"[WARNING] Ollama returned status code {res.status_code}")
    except requests.exceptions.ConnectionError:
        print("\n" + "=" * 60)
        print("[CRITICAL] Ollama is not running on localhost:11434!")
        print("Jarvis requires Ollama to think. Please start the Ollama application or run 'ollama serve' in a terminal.")
        print("=" * 60 + "\n")
        sys.exit(1)
    except Exception as e:
        print(f"[Note] Ollama ping failed: {e}")

    print("All startup checks passed. Initializing Jarvis V2...\n")


if __name__ == "__main__":
    check_environment()
    
    try:
        import voice_assistant
    except KeyboardInterrupt:
        print("\nShutting down Jarvis cleanly...")
        sys.exit(0)
