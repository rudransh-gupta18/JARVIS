"""
speech.py — High-Performance Indian Male Neural TTS Engine for Jarvis
Uses Microsoft Edge Neural Voices (en-IN-PrabhatNeural & hi-IN-MadhurNeural)
with automatic offline SAPI5 fallback and sensitive barge-in interruption.
"""

import threading
import time
import queue
import os
import glob
import asyncio
import pygame
import sounddevice as sd
from wake_word import check_for_wake_word

pygame.mixer.init()

is_speaking = False
stop_requested = False
lock = threading.Lock()

speech_queue = queue.Queue()

# Indian Male Neural Voices (Zero cost, ultra-realistic)
VOICE_EN = "en-IN-PrabhatNeural"  # Professional Indian Male (English)
VOICE_HI = "hi-IN-MadhurNeural"   # Authentic Indian Male (Hindi)


def _cleanup_temp_audio():
    """Removes stale temp mp3 files on startup."""
    for f in glob.glob("temp_*.mp3") + glob.glob("test_voice*.mp3"):
        try:
            os.remove(f)
        except Exception:
            pass

_cleanup_temp_audio()


def detect_language(text: str) -> str:
    """Detects Devanagari script for Hindi/Marathi or defaults to Indian English."""
    for char in text:
        if '\u0900' <= char <= '\u097F':
            return VOICE_HI
    return VOICE_EN


def _generate_edge_tts(text: str, filename: str, voice: str):
    """Generates speech via Microsoft Edge Neural TTS with responsive pace."""
    import edge_tts
    communicate = edge_tts.Communicate(text=text, voice=voice, rate="+15%")
    asyncio.run(communicate.save(filename))


def _speak_offline_fallback(text: str):
    """Offline SAPI5 TTS fallback if network fails."""
    try:
        import pyttsx3
        engine = pyttsx3.init("sapi5")
        engine.setProperty("rate", 180)
        engine.setProperty("volume", 1.0)
        engine.say(str(text)[:300])
        engine.runAndWait()
        engine.stop()
    except Exception as e:
        print(f"[Offline TTS Error] {e}")


def _speech_worker():
    global is_speaking, stop_requested

    while True:
        text = speech_queue.get()
        if text is None:
            break

        with lock:
            if stop_requested:
                speech_queue.task_done()
                continue

            is_speaking = True

            if text.strip():
                print("Jarvis:", text.strip())
                filename = f"temp_{int(time.time()*1000)}.mp3"
                generated_neural = False

                # Step 1: Generate Neural Audio (Edge-TTS)
                try:
                    voice = detect_language(text)
                    _generate_edge_tts(text, filename, voice)
                    generated_neural = os.path.exists(filename) and os.path.getsize(filename) > 0
                except Exception as gen_err:
                    print(f"[Speech Note] Network TTS generation failed: {gen_err}")

                # Step 2: Play Neural Audio with interruption monitoring
                if generated_neural:
                    try:
                        pygame.mixer.music.load(filename)
                        pygame.mixer.music.play()

                        # Safe mic stream for barge-in interruption
                        stream = None
                        try:
                            stream = sd.InputStream(device=1, samplerate=16000, channels=1, dtype="int16", blocksize=1280)
                            stream.start()
                        except Exception:
                            stream = None

                        while pygame.mixer.music.get_busy():
                            if stop_requested:
                                pygame.mixer.music.stop()
                                break

                            if stream:
                                try:
                                    audio, _ = stream.read(1280)
                                    if check_for_wake_word(audio):
                                        print("\n[Jarvis Interrupted — user spoke 'Hey Jarvis']")
                                        pygame.mixer.music.stop()
                                        stop_requested = True
                                        break
                                except Exception:
                                    pass

                            time.sleep(0.01)

                        if stream:
                            try:
                                stream.stop()
                                stream.close()
                            except Exception:
                                pass

                    except Exception as play_err:
                        print(f"[Speech Playback Error] {play_err}")

                    finally:
                        try:
                            pygame.mixer.music.unload()
                            if os.path.exists(filename):
                                os.remove(filename)
                        except Exception:
                            pass

                else:
                    # Offline fallback runs ONLY if Edge-TTS failed to generate
                    _speak_offline_fallback(text)

        is_speaking = False
        speech_queue.task_done()
        time.sleep(0.05)


# Start background speech daemon
threading.Thread(target=_speech_worker, daemon=True).start()


def stop_speaking():
    global stop_requested
    stop_requested = True
    while not speech_queue.empty():
        try:
            speech_queue.get_nowait()
            speech_queue.task_done()
        except queue.Empty:
            break
    try:
        pygame.mixer.music.stop()
    except Exception:
        pass


def speak(text: str):
    global stop_requested
    stop_requested = False
    if text and str(text).strip():
        speech_queue.put(text)


def wait_until_done() -> bool:
    speech_queue.join()
    while is_speaking:
        time.sleep(0.05)
    return stop_requested


def reset_interruption():
    global stop_requested
    stop_requested = False