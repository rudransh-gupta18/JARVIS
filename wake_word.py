import openwakeword
from openwakeword.model import Model

import sounddevice as sd
import numpy as np
import time


print("Loading wake word system...")


model = Model(
    wakeword_models=[
        "alexa"
    ]
)


print("Wake word system ready")


MIC_DEVICE = 1


def listen_for_wake_word():

    print("Waiting for Alexa...")


    with sd.InputStream(
        device=MIC_DEVICE,
        samplerate=16000,
        channels=1,
        dtype="int16",
        blocksize=1280
    ) as stream:

        # Aggressively flush the initial buffer to avoid hearing lingering TTS
        for _ in range(5):
            stream.read(1280)

        while True:


            audio, overflowed = stream.read(1280)


            audio = np.squeeze(audio)


            # OpenWakeWord expects int16 PCM
            audio = np.asarray(
                audio,
                dtype=np.int16
            )


            prediction = model.predict(
                audio
            )


            score = float(
                prediction["alexa"]
            )


            if score > 0.01:
                print(
                    "Alexa score:",
                    score
                )


            if score > 0.5:

                print(
                    "Jarvis activated!"
                )


                time.sleep(1)

                return True

# Dedicated model for interruption to avoid state collision with the main loop
interrupt_model = Model(wakeword_models=["alexa"])

def check_for_wake_word(audio_chunk):
    # Quick check for wake word in a chunk (non-blocking)
    audio = np.squeeze(audio_chunk)
    audio = np.asarray(audio, dtype=np.int16)
    prediction = interrupt_model.predict(audio)
    if float(prediction["alexa"]) > 0.5:
        # Reset the buffer so it doesn't immediately trigger again on the next word
        if hasattr(interrupt_model, 'reset'):
            interrupt_model.reset()
        return True
    return False