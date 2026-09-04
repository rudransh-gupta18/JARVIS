from wake_word import listen_for_wake_word
from voice import listen
from brain import ask_ai_stream, detect_intent
from speech import speak, stop_speaking, is_speaking, wait_until_done, reset_interruption
from computer import execute_action
from agent import run_agent
from services.reminders import set_speak_callback

import time
import re

print("=" * 50)
print("        JARVIS VOICE ASSISTANT V2")
print("=" * 50)

def speak_sync(text):
    """Speaks text and waits for audio playback to finish completely."""
    speak(text)
    wait_until_done()

# Hook reminders to speak when timers expire
set_speak_callback(speak_sync)

# Startup
speak_sync("Good day, Sir. Jarvis is ready.")
time.sleep(0.5)

# How long to wait for the user to say something before going back to sleep (seconds)
CONVERSATION_TIMEOUT = 8

while True:

    # =========================
    # WAIT FOR WAKE WORD
    # =========================
    reset_interruption()
    print("\nWaiting for 'Hey Jarvis'...")
    listen_for_wake_word()

    speak_sync("Yes, Sir?")

    # =========================
    # CONVERSATION LOOP
    # =========================
    while True:
        reset_interruption()

        # Listen — if user doesn't speak within timeout, go back to sleep
        command = listen(idle_timeout=CONVERSATION_TIMEOUT)
        command = command.strip()

        # Empty string means timeout — user went silent, go back to sleep
        if len(command) < 2:
            speak_sync("I'll be here when you need me, Sir.")
            print("Going back to sleep...")
            break   # Exit conversation loop → back to wake word

        print("Command received:", command)

        # =========================
        # INTENT CLASSIFICATION (6-Tier Router)
        # =========================
        intent = detect_intent(command)
        print(f"[Intent detected] {intent}")

        # Tier 1, 2, 3, 4: Direct Deterministic Service (0ms execution)
        if intent.get("type") == "direct_service":
            res = intent.get("result", "")
            if res:
                speak_sync(res)
            time.sleep(0.05)
            continue

        # Interrupt — stop speaking and immediately listen again
        if intent.get("type") == "interrupt":
            stop_speaking()
            print("[Interrupted — listening for new command...]")
            speak_sync("Yes?")
            time.sleep(0.05)
            continue

        # Tier 5: Vision-based Agent Task (multi-step computer control)
        if intent.get("type") == "agent_task":
            task_desc = intent.get("task", command)

            # Failsafe: Divert PPT tasks directly to python-pptx presentation engine
            if re.search(r"\b(ppt|pptx|ppd|presentation|powerpoint|slides)\b", task_desc, re.IGNORECASE):
                from services import presentation
                res = presentation.create_presentation(task_desc)
                speak_sync(res)
                time.sleep(0.1)
                continue

            run_agent(task_desc, speak_fn=speak_sync, listen_fn=listen)
            time.sleep(0.1)
            continue

        # Tier 6: Conversational Chat (LLaMA 3.1 Streaming Brain)
        current_sentence = ""
        interrupted = False

        for chunk in ask_ai_stream(command, intent=intent):
            current_sentence += chunk

            if any(punct in chunk for punct in ['.', '!', '?', '\n']):
                sentence_to_speak = current_sentence.strip()
                if sentence_to_speak:
                    speak(sentence_to_speak)
                    # When Jarvis asks a question, stop generating further sentences and wait for user's answer
                    if sentence_to_speak.endswith("?"):
                        current_sentence = ""
                        break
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
            speak_sync("Yes?")
            time.sleep(0.05)

        # Gap before listening again
        time.sleep(0.05)