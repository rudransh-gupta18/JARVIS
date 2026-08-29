import os
import sys

def check_dependencies():
    try:
        import requests
        import sounddevice
        import openwakeword
        import faster_whisper
        import gtts
        import pygame
        print("All dependencies are satisfied. Booting up Jarvis...")
    except ImportError as e:
        print(f"Missing dependency: {e}")
        print("Please run: pip install requests sounddevice openwakeword faster-whisper gTTS pygame")
        sys.exit(1)

if __name__ == "__main__":
    check_dependencies()
    
    # Import the main voice assistant loop
    try:
        import voice_assistant
    except KeyboardInterrupt:
        print("\nShutting down Jarvis...")
        sys.exit(0)
