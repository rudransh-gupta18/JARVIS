"""
router.py — Explicit 6-Tier Hierarchical Command Router for Jarvis V2

Routing Hierarchy:
1. Safety-critical (Shutdown/Restart requiring confirmation)
2. Exact instant OS commands (Time, Date, Volume, Mute, Screenshot, Lock, Sleep)
3. Deterministic Services (RAM/CPU/Battery, Weather, File search, Downloads cleanup, Timers/Reminders)
4. Simple App / Website launching
5. Multi-step Visual Automation → Agent Task
6. Fallback → LLaMA 3.1 Conversational Brain
"""

import re
from services import system, weather, files, web_search, reminders, daily_context as daily_ctx, presentation

# ─────────────────────────────────────────────
# Tier 1 & 2: Exact Instant & Safety Actions
# ─────────────────────────────────────────────

INSTANT_ACTIONS = [
    # ── Time & Date ──
    (r"\b(what('s| is)? (the )?time|tell me (the )?time|current time|kya time (hua|hai)|time kya (hai|hua)|kitne baje|samay kya)\b",
     lambda m, t: system_action("get_time")),
    (r"\b(what('s| is)? (the )?date|tell me (the )?date|today('s)? date|current date|aaj kya date hai|aaj ka din|aaj ki tarikh)\b",
     lambda m, t: system_action("get_date")),

    # ── Volume Control ──
    (r"\b(volume up|increase volume|louder|sound up|awaaz (badhao|badao|tez karo)|volume (badhao|badao|tez karo))\b",
     lambda m, t: system_action("volume_up")),
    (r"\b(volume down|decrease volume|lower volume|quieter|sound down|awaaz (kam|dheemi) karo|volume kam karo)\b",
     lambda m, t: system_action("volume_down")),
    (r"\b(mute( volume)?|unmute|awaaz band karo|silent karo)\b",
     lambda m, t: system_action("mute")),
    (r"\b(what('s| is)? (the )?volume|check volume|volume level|volume kitna hai)\b",
     lambda m, t: system_action("get_volume")),

    # ── Lock & Screen ──
    (r"\b(take (a )?screenshot|capture (the )?screen|screenshot le lo|screen capture)\b",
     lambda m, t: system_action("screenshot")),
    (r"\b(lock (the )?(screen|pc|computer|laptop)|screen lock karo)\b",
     lambda m, t: system_action("lock_screen")),
    (r"\b(put (the )?(pc|computer|laptop) to sleep|sleep (pc|computer))\b",
     lambda m, t: system_action("sleep")),

    # ── Power / Shutdown & Restart Safety Gate ──
    (r"\b(yes shutdown|yes restart|confirm shutdown|confirm restart|really shutdown|really restart|confirm|haan band karo|haan restart karo)\b",
     lambda m, t: system_action("confirm_action")),
    (r"\b(cancel shutdown|cancel restart|abort shutdown|abort restart|shutdown cancel karo|restart cancel karo|cancel|mat karo)\b",
     lambda m, t: system_action("cancel_shutdown")),
    (r"\b(shutdown|turn off|power off)( (the|my|this|your))?( (pc|computer|laptop|system))?\b|\bband karo computer\b",
     lambda m, t: system_action("shutdown")),
    (r"\b(restart|reboot)( (the|my|this|your))?( (pc|computer|laptop|system))?\b|\brestart karo\b",
     lambda m, t: system_action("restart")),
]


# ─────────────────────────────────────────────
# Tier 3: Deterministic Services
# ─────────────────────────────────────────────

SERVICE_PATTERNS = [
    # ── System Hardware Stats (RAM / CPU / Battery / Top Processes) ──
    (r"\b(ram|memory|what('s| is) (my|the)? ram usage|ram usage|how much ram|memory usage|what('s| is) using (the )?most (ram|memory))\b",
     lambda m, t: {"type": "direct_service", "result": system.get_ram_usage()}),
    (r"\b(cpu usage|how much cpu|cpu percent|processor usage)\b",
     lambda m, t: {"type": "direct_service", "result": system.get_cpu_usage()}),
    (r"\b(battery( status| percent| percentage)?|how much battery|charge kitna hai)\b",
     lambda m, t: {"type": "direct_service", "result": system.get_battery_status()}),
    (r"\b(top processes|heavy apps|what('s| is) using my resources)\b",
     lambda m, t: {"type": "direct_service", "result": system.get_top_processes()}),

    # ── Weather ──
    (r"\b(weather|mausam|temperature|forecast|barish hogi kya|how hot|how cold)\b",
     lambda m, t: handle_weather(t)),

    # ── Downloads & File Organizer ──
    (r"\b(organize (my )?downloads( folder)?|clean (up )?(my )?downloads|downloads folder saaf karo)\b",
     lambda m, t: {"type": "direct_service", "result": files.organize_downloads()}),

    # ── File / Project Search ──
    (r"\b(?:find|search for|locate|kahan hai) (?:file|folder|project|document)?\s*(.+)\b",
     lambda m, t: {"type": "direct_service", "result": files.find_files(m.group(1))}),

    # ── Timers & Reminders ──
    (r"\b(?:set (?:a )?timer for|timer lagao) (\d+)\s*(min|minute|hour|sec|second)s?(?: for (.+))?\b",
     lambda m, t: handle_timer(m)),
    (r"\b(?:remind me (?:at|in)|set (?:a )?reminder (?:at|in)) (.+?)(?: to | for |: )(.+)\b",
     lambda m, t: {"type": "direct_service", "result": reminders.add_reminder(m.group(1), m.group(2))}),
    (r"\b(my reminders|active reminders|list reminders|kya reminders hai)\b",
     lambda m, t: {"type": "direct_service", "result": reminders.list_reminders()}),
]


# ─────────────────────────────────────────────
# Helper functions for service execution
# ─────────────────────────────────────────────

def system_action(action_name: str) -> dict:
    from computer import execute_action
    res = execute_action({"action": action_name})
    return {"type": "direct_service", "result": res}


def handle_weather(text: str) -> dict:
    # Extract city name if specified like "weather in Mumbai"
    city_match = re.search(r"weather (?:in|for|at) ([a-zA-Z\s]+)", text, re.IGNORECASE)
    city = city_match.group(1).strip() if city_match else ""
    return {"type": "direct_service", "result": weather.get_weather(city)}


def handle_timer(match) -> dict:
    val = int(match.group(1))
    unit = match.group(2).lower()
    label = match.group(3) or "Timer"
    mult = 60 if "min" in unit else (3600 if "hour" in unit else 1)
    return {"type": "direct_service", "result": reminders.add_timer(val * mult, label)}


# ─────────────────────────────────────────────
# Tier 4: App Launching
# ─────────────────────────────────────────────

APP_LAUNCH_PATTERNS = [
    r"^(?:please )?(?:open|launch|start|run) ([a-zA-Z0-9\s]+?)(?: please)?$",
    r"^([a-zA-Z0-9\s]+?) (?:kholo|chalu karo|open karo)$",
]

KNOWN_APPS = {
    "vs code", "vscode", "visual studio code", "notepad", "chrome",
    "google chrome", "spotify", "whatsapp", "discord", "file explorer",
    "explorer", "calculator", "calc", "task manager", "paint", "word",
    "excel", "powerpoint", "camera", "settings", "browser", "youtube",
    "google", "gmail", "github", "reddit", "netflix", "instagram", "twitter"
}

# Multi-step action triggers that MUST bypass single-app launch and route to Agent
AGENT_TRIGGERS = [
    r"\b(and (search|find|write|type|download|open))\b",
    r"\b(search (google|web) for)\b",
    r"\b(write an email)\b"
]


# ─────────────────────────────────────────────
# Main Router
# ─────────────────────────────────────────────

def fast_route(text: str) -> dict | None:
    """
    Evaluates text through the explicit 6-tier routing hierarchy:
    Returns dict if handled in 0ms, or None if fallback to LLM is needed.
    """
    clean_text = text.lower().strip().rstrip(".!?")
    if not clean_text:
        return None

    # Interrupt commands – stop speaking and listen for next instruction
    # Must be short commands, not "listen to music" etc.
    if re.fullmatch(r"(stop( it| now)?|hey[,\s]+listen|listen up|yes\??|continue with (the )?plan)", clean_text, re.IGNORECASE):
        print("[Router Tier 0] Interrupt detected")
        return {"type": "interrupt"}

    # PPT / Presentation Generation (Direct Deterministic Service via python-pptx)
    if re.search(r"\b(ppt|pptx|ppd|presentation|powerpoint|slides)\b", clean_text, re.IGNORECASE):
        from services import presentation
        # Pass the raw (unstripped) text — presentation.py does proper LLM-based topic extraction
        print(f"[Router Tier 3] Presentation requested: '{text}'")
        return {"type": "direct_service", "result": presentation.create_presentation(text)}

    # Document & Assignment PDF Solver (Direct Deterministic Service via pypdf & reportlab)
    if (re.search(r"\b(?:pdf|pdfs|assignment|assignments|homework|question paper|solutions?|solve)\b", clean_text, re.IGNORECASE) and 
        any(w in clean_text for w in ["answer", "answers", "solve", "give me", "check", "summarize", "solution", "solutions", "download", "downloads", "folder", "two", "both"])):
        from services import document_solver
        print(f"[Router Tier 3] Document/Assignment Solver requested: '{text}'")
        return {"type": "direct_service", "result": document_solver.process_and_solve_assignments(text)}

    # Spotify quick-launch (MUST be before AGENT_TRIGGERS to avoid vision-agent loop)
    # Catches: "play ... on spotify", "player ... on spotify", "listen to ... on spotify", etc.
    spotify_query_match = re.search(r"\b(?:play(?:er)?|start|stream|listen to|chalao|bajao)\s+(.+?)\s+on spotify\b", clean_text, re.IGNORECASE)
    if spotify_query_match:
        from computer import play_spotify
        query = spotify_query_match.group(1).strip()
        print(f"[Router Tier 3.5] Spotify launch: {query}")
        return {"type": "direct_service", "result": play_spotify(query)}

    if "spotify" in clean_text and any(w in clean_text for w in ["play", "player", "song", "spong", "music", "gaana", "track"]):
        from computer import play_spotify
        query = re.sub(r"\b(player|play|start|stream|listen to|open|and|on|in|spotify|song|spong|music|gaana|a|an|the|please)\b", " ", clean_text, flags=re.IGNORECASE).strip()
        query = re.sub(r"\s+", " ", query)
        if not query:
            query = "Trending Songs"
        print(f"[Router Tier 3.5] Spotify smart launch: {query}")
        return {"type": "direct_service", "result": play_spotify(query)}

    # YouTube quick-launch
    yt_query_match = re.search(r"\bplay (.+?) on (?:youtube|yt)\b", clean_text, re.IGNORECASE)
    if yt_query_match:
        from computer import play_youtube
        query = yt_query_match.group(1).strip()
        print(f"[Router Tier 3.5] YouTube launch: {query}")
        return {"type": "direct_service", "result": play_youtube(query)}

    for agent_pat in AGENT_TRIGGERS:
        if re.search(agent_pat, clean_text, re.IGNORECASE):
            print(f"[Router Tier 5] Routed to Vision Agent: {clean_text}")
            return {"type": "agent_task", "task": text}

    # Step 1 & 2: Check Instant & Safety Actions
    for pattern, handler in INSTANT_ACTIONS:
        match = re.search(pattern, clean_text, re.IGNORECASE)
        if match:
            print(f"[Router Tier 1/2] Instant Action Matched: {clean_text}")
            return handler(match, clean_text)

    # Step 3: Check Deterministic Services
    for pattern, handler in SERVICE_PATTERNS:
        match = re.search(pattern, clean_text, re.IGNORECASE)
        if match:
            print(f"[Router Tier 3] Service Matched: {pattern}")
            return handler(match, clean_text)

    # Check for daily context query
    if re.search(r"\b(what (was i doing|did i do|my (recent|daily) (activity|context|tasks)|what did i do today))\b", clean_text, re.IGNORECASE):
        print("[Router Tier 3] Daily context query")
        return {"type": "direct_service", "result": daily_ctx.format_context_for_speech()}

    # Step 3.5: Generic music / song launch (no specific query)
    if re.search(r"\b(play (a )?song|start (a |the )?song|play music|start music|gaana bajao|koi gaana chalao)\b", clean_text, re.IGNORECASE):
        from computer import open_app
        return {"type": "direct_service", "result": open_app("spotify")}

    # Step 4: Check Simple App / Website Launch
    for pattern in APP_LAUNCH_PATTERNS:
        match = re.match(pattern, clean_text, re.IGNORECASE)
        if match:
            raw_target = match.group(1).strip().lower()
            target = re.sub(r"^(?:my|the|a|an)\s+", "", raw_target).strip()
            if target in KNOWN_APPS or len(target.split()) <= 2:
                from computer import open_app
                print(f"[Router Tier 4] App Launch Matched: {target}")
                return {"type": "direct_service", "result": open_app(target)}

    # Step 4.5: Dynamic Code & Self-Extending Tool Engine (Autonomous programmatic actions)
    from services import dynamic_executor
    if dynamic_executor.is_actionable_task(clean_text):
        print(f"[Router Tier 4.5] Dynamic Code Execution requested: '{text}'")
        return {"type": "direct_service", "result": dynamic_executor.generate_and_execute_task(text)}

    # Step 6: None -> Fallback to LLaMA 3.1 Brain
    return None
