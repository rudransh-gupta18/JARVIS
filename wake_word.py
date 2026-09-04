import openwakeword
from openwakeword.model import Model

import sounddevice as sd
import numpy as np
import time

print("Loading wake word system...")

# Load the official 'hey_jarvis' model (and alexa as fallback trigger)
model = Model(
    wakeword_models=[
        "hey_jarvis",
        "alexa"
    ]
)

print("Wake word system ready (Wake words: 'Hey Jarvis' / 'Alexa')")

MIC_DEVICE = 1

# Sensitive threshold for easy activation without shouting
WAKE_THRESHOLD = 0.25

def listen_for_wake_word():
    print("Waiting for 'Hey Jarvis'...")

    with sd.InputStream(
        device=MIC_DEVICE,
        samplerate=16000,
        channels=1,
        dtype="int16",
        blocksize=1280
    ) as stream:

        # Flush initial buffer to clear residual audio
        for _ in range(8):
            stream.read(1280)

        last_trigger_time = 0.0   # cooldown guard

        while True:
            audio, overflowed = stream.read(1280)
            audio = np.squeeze(audio)
            audio = np.asarray(audio, dtype=np.int16)

            prediction = model.predict(audio)
            jarvis_score = float(prediction.get("hey_jarvis", 0.0))
            alexa_score  = float(prediction.get("alexa", 0.0))
            max_score = max(jarvis_score, alexa_score)

            if max_score > 0.08:
                print(f"Wake word score: {max_score:.3f}")

            now = time.time()
            if max_score > WAKE_THRESHOLD and (now - last_trigger_time) > 2.0:
                last_trigger_time = now
                print("Jarvis activated!")
                # Reset model state so accumulated score doesn't carry into next loop
                if hasattr(model, 'reset'):
                    model.reset()
                # Drain audio buffer to clear the tail of the wake word sound
                for _ in range(6):
                    stream.read(1280)
                time.sleep(0.3)
                return True

# Dedicated model for interruption to avoid state collision
interrupt_model = Model(wakeword_models=["hey_jarvis", "alexa"])

def check_for_wake_word(audio_chunk):
    """
    Very sensitive check (0.18) during audio playback to cut through speaker sound.
    """
    audio = np.squeeze(audio_chunk)
    audio = np.asarray(audio, dtype=np.int16)
    prediction = interrupt_model.predict(audio)
    jarvis_score = float(prediction.get("hey_jarvis", 0.0))
    alexa_score = float(prediction.get("alexa", 0.0))
    if max_score > 0.12:
        if hasattr(interrupt_model, 'reset'):
            interrupt_model.reset()
        return True
    return False