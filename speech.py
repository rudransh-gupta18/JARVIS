import threading
import time
import queue
import os
from gtts import gTTS
import pygame
import sounddevice as sd
from wake_word import check_for_wake_word

pygame.mixer.init()

is_speaking = False
stop_requested = False
lock = threading.Lock()

speech_queue = queue.Queue()

def detect_language(text):
    # If the text contains Devanagari characters, it's Hindi or Marathi
    for char in text:
        if '\u0900' <= char <= '\u097F':
            return 'hi' # gTTS 'hi' sounds great for both Hindi and Marathi
    return 'en'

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
                
                try:
                    lang = detect_language(text)
                    tts = gTTS(text=text, lang=lang)
                    
                    filename = f"temp_{int(time.time()*1000)}.mp3"
                    tts.save(filename)
                    
                    pygame.mixer.music.load(filename)
                    pygame.mixer.music.play()
                    
                    # Wait for audio to finish, but continuously check if user interrupted
                    with sd.InputStream(device=1, samplerate=16000, channels=1, dtype="int16", blocksize=1280) as stream:
                        for _ in range(3): # Flush buffer
                            stream.read(1280)
                            
                        while pygame.mixer.music.get_busy():
                            if stop_requested:
                                pygame.mixer.music.stop()
                                break
                            
                            # Check for wake word ("Alexa") interruption
                            audio, _ = stream.read(1280)
                            if check_for_wake_word(audio):
                                print("\n[Jarvis Interrupted]")
                                pygame.mixer.music.stop()
                                stop_requested = True
                                break
                            
                            time.sleep(0.01)
                            
                    # Cleanup file
                    pygame.mixer.music.unload()
                    try:
                        os.remove(filename)
                    except:
                        pass
                        
                except Exception as e:
                    print("Speech Error:", e)
                    
        is_speaking = False
        speech_queue.task_done()
        time.sleep(0.1)

# Start the worker thread
threading.Thread(target=_speech_worker, daemon=True).start()

def stop_speaking():
    global stop_requested
    stop_requested = True
    # Clear out all pending sentences
    while not speech_queue.empty():
        try:
            speech_queue.get_nowait()
            speech_queue.task_done()
        except queue.Empty:
            break
    pygame.mixer.music.stop()

def speak(text):
    global stop_requested
    stop_requested = False # Reset flag for new speech
    if text and str(text).strip():
        speech_queue.put(text)

def wait_until_done():
    speech_queue.join()
    while is_speaking:
        time.sleep(0.1)
    
    # Return true if we were interrupted so the main loop knows
    return stop_requested

def reset_interruption():
    global stop_requested
    stop_requested = False