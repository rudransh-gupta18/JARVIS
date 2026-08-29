from wake_word import listen_for_wake_word
from voice import listen
from brain import ask_ai_stream
from speech import speak, is_speaking, wait_until_done, reset_interruption

import time

print("=" * 50)
print("        JARVIS VOICE ASSISTANT")
print("=" * 50)

# Startup
speak("Good day, Sir. Jarvis is ready.")
wait_until_done()
time.sleep(1)

# How long to wait for the user to say something before going back to sleep (seconds)
CONVERSATION_TIMEOUT = 8

while True:

    # =========================
    # WAIT FOR WAKE WORD
    # =========================
    reset_interruption()
    print("\nWaiting for wake word...")
    listen_for_wake_word()
    print("Jarvis activated!")
    time.sleep(0.4)

    speak("Yes, Sir?")
    wait_until_done()
    time.sleep(0.3)

    # =========================
    # CONVERSATION LOOP
    # =========================
    # Once activated, Jarvis stays awake and listens continuously.
    # No need to say "Alexa" again. He only goes back to sleep
    # if you stay silent for CONVERSATION_TIMEOUT seconds.

    while True:
        reset_interruption()

        # Listen — if user doesn't speak within timeout, go back to sleep
        command = listen(idle_timeout=CONVERSATION_TIMEOUT)
        command = command.strip()

        # Empty string means timeout — user went silent, go back to sleep
        if len(command) < 2:
            speak("I'll be here when you need me, Sir.")
            wait_until_done()
            print("Going back to sleep...")
            break   # Exit conversation loop → back to wake word

        print("Command received:", command)

        # =========================
        # AI RESPONSE & SPEAK ANSWER
        # =========================
        current_sentence = ""
        interrupted = False

        for chunk in ask_ai_stream(command):
            current_sentence += chunk

            if any(punct in chunk for punct in ['.', '!', '?', '\n']):
                sentence_to_speak = current_sentence.strip()
                if sentence_to_speak:
                    speak(sentence_to_speak)
                current_sentence = ""

            # If Jarvis was interrupted, stop generating more
            from speech import stop_requested
            if stop_requested:
                interrupted = True
                break

        # Speak any remaining text if not interrupted
        if current_sentence.strip() and not interrupted:
            speak(current_sentence.strip())

        # Wait for speech to finish
        was_interrupted = wait_until_done()

        if was_interrupted:
            print("\n[Interrupted — listening for new command...]")
            speak("Yes?")
            wait_until_done()
            time.sleep(0.2)
            # Stay in conversation loop, the next iteration will listen immediately

        # Small gap before listening again
        time.sleep(0.3)