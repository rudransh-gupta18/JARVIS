import sounddevice as sd
import numpy as np
from faster_whisper import WhisperModel
import time

print("Loading voice model...")

model = WhisperModel(
    "small",
    device="cuda",
    compute_type="float16"
)

print("Whisper model loaded on GPU")

# Languages Jarvis should actively listen for
# 'en' = English, 'hi' = Hindi, 'mr' = Marathi
SUPPORTED_LANGUAGES = {"en", "hi", "mr"}


def _detect_language(audio: np.ndarray) -> str:
    """
    Run Whisper's built-in language detector on the first 30s of audio.
    Returns the detected language code (e.g. 'en', 'hi', 'mr').
    If the detected language is not in our supported set, fallback to English.
    """
    # faster_whisper exposes language detection via the feature extractor
    features = model.feature_extractor(audio)
    language_probs = model.model.detect_language(features)[0]  # returns list of (lang, prob)

    # language_probs is a list of (lang_code, probability) tuples
    # Sort by probability descending
    sorted_langs = sorted(language_probs, key=lambda x: x[1], reverse=True)

    for lang_code, prob in sorted_langs:
        if lang_code in SUPPORTED_LANGUAGES and prob > 0.3:
            print(f"Detected language: {lang_code} (confidence: {prob:.2f})")
            return lang_code

    # fallback to English
    print(f"Defaulting to English (top detected: {sorted_langs[0][0]} {sorted_langs[0][1]:.2f})")
    return "en"


def listen(idle_timeout=8):
    """
    Record audio until silence is detected or max time is reached.
    idle_timeout: seconds to wait for the user to START speaking.
                  If they don't speak within this window, return "" to signal going to sleep.
    """
    print("Listening... Speak now.")

    sample_rate = 16000
    audio_chunks = []

    silence_limit = 1.5
    silence_count = 0

    chunk_duration = 0.1
    chunk_size = int(sample_rate * chunk_duration)

    start_time = time.time()
    speech_started_time = None

    with sd.InputStream(
        samplerate=sample_rate,
        channels=1,
        dtype="float32"
    ) as stream:

        # Flush stale mic buffer
        for _ in range(2):
            stream.read(chunk_size)

        speaking = False

        while True:
            audio, overflowed = stream.read(chunk_size)
            audio = np.squeeze(audio)
            volume = np.max(np.abs(audio))

            if volume > 0.02:
                if not speaking:
                    speech_started_time = time.time()
                speaking = True
                silence_count = 0
                audio_chunks.append(audio)

            elif speaking:
                silence_count += chunk_duration
                audio_chunks.append(audio)

                if silence_count >= silence_limit:
                    break

            else:
                # User hasn't started speaking yet
                # If idle for too long, give up and return "" so the caller knows to go back to sleep
                if time.time() - start_time > idle_timeout:
                    print("No speech detected, going back to sleep...")
                    return ""

            if time.time() - start_time > 30:
                break

    if len(audio_chunks) == 0:
        return ""

    print("Recognizing...")

    audio = np.concatenate(audio_chunks)

    # Step 1: Detect the language explicitly
    try:
        detected_lang = _detect_language(audio)
    except Exception:
        # If detection fails for any reason, fall back gracefully
        detected_lang = "en"

    # Step 2: Transcribe with the explicitly detected language
    # This is much more accurate than leaving language=None (auto-detect often picks English)
    segments, info = model.transcribe(
        audio,
        language=detected_lang,
        beam_size=5,
        vad_filter=True,
        vad_parameters=dict(
            min_silence_duration_ms=500,
        ),
        condition_on_previous_text=False,
        temperature=0,
    )

    text = ""
    for segment in segments:
        text += segment.text

    text = text.strip()

    print("You:", text)

    return text