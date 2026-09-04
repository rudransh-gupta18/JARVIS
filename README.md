# ⚡ JARVIS AI V2 — Autonomous Desktop Intelligence & Voice Assistant

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Ollama](https://img.shields.io/badge/LLM-Llama_3.1_%7C_LLaVA-orange.svg)](https://ollama.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

An advanced, privacy-first, locally hosted AI desktop companion combining **Llama 3.1 conversational reasoning**, **LLaVA 7B computer vision automation**, **0ms deterministic intent routing**, **persistent project memory**, and **multilingual neural speech**.

---

## 🏛️ System Architecture

```mermaid
flowchart TD
    User([🎙️ User Voice Input]) --> Mic[SoundDevice / Mic Stream]
    Mic --> WW[Wake Word Engine\n'Hey Jarvis' OpenWakeWord]
    WW --> Whisper[Whisper 'Small' Multilingual GPU\nLanguage Detection & Transcription]
    
    Whisper --> Router{0ms 6-Tier Fast Router}
    
    Router -->|Tier 1: Safety Gate| Safety[Confirmation Gate\nShutdown / Restart with 30s TTL]
    Router -->|Tier 2: Instant OS| OS[Volume / Time / Date / Screenshot / Lock]
    Router -->|Tier 3: Services| Services[RAM / CPU / Weather / Files / Timers]
    Router -->|Tier 4: App Launch| App[Browser / Desktop App Launch]
    Router -->|Tier 5: Compound Goal| Planner[Hierarchical Agent Planner\nLLaMA 3.1 Task Decomposition]
    Router -->|Tier 6: Conversational| LLaMA[LLaMA 3.1 Neural Brain\nStreaming & Memory Extraction]
    
    Planner --> VisionAgent[Vision Computer Agent\nLLaVA 7B Screen Analysis + PyAutoGUI]
    VisionAgent --> Screen[🖥️ Screen Execution & Step Verification]
    
    LLaMA --> Memory[(💾 Structured Long-Term\n& Persistent Task Memory)]
    
    OS --> TTS[Microsoft Edge Neural TTS\nIndian Male Voices]
    Services --> TTS
    LLaMA --> TTS
    
    TTS --> AudioOut([🔊 Speaker Output\n+ Real-time Barge-in Interruption])
```

---

## ✨ Core Highlights & Features

### 1. 🧠 Hierarchical Agent Planning & Vision Automation
* **Task Decomposition:** Translates complex open-ended goals (*"Make a PowerPoint on Black Holes"*, *"Search YouTube for Python tutorials"*) into discrete, verifiable sub-goals via LLaMA 3.1.
* **LLaVA Vision Feedback:** Reads the screen at each sub-goal, locates UI targets, performs clicks/typing, and verifies progress.
* **Safety Sandbox:** Enforces a strict command verb allowlist, prevents clipboard clobbering, and includes an instant top-left mouse fail-safe.

### 2. ⚡ 6-Tier 0ms Hybrid Intent Router
* Common commands (*Time, Date, Volume, Screenshot, Apps, Hardware Stats*) execute in **`< 1ms`** without hitting heavy LLMs.
* Eliminates VRAM model-swapping latency and provides instantaneous audio responses.

### 3. 💾 Structured Long-Term & Persistent Task Memory
* **Semantic Facts:** Automatically extracts personal facts with timestamps and upsert conflict resolution.
* **Ongoing Project State Tracking:** Remembers active projects, your last action taken, and next planned steps across sessions.
* **Crash-Resilient Atomic Writes:** Uses `.tmp` sync and `os.replace` to prevent memory corruption.

### 4. 🇮🇳 Authentic Neural Voice & Barge-In
* **Indian Male Neural Voice:** Powered by Microsoft Edge Neural Voices (`en-IN-PrabhatNeural` for English and `hi-IN-MadhurNeural` for Hindi).
* **Live Interruption (Barge-In):** Say *"Hey Jarvis"* while he is speaking to immediately halt audio output and issue a new command.

### 5. 🖥️ Real-time Live HUD & Telemetry Dashboard (`dashboard.py`)
* Modern dark-themed telemetry window monitoring live CPU/RAM/Battery metrics, long-term memory facts, active task states, and real-time vision agent audit streams.

---

## 📂 Project Structure

```
Jarvis-AI/
├── main.py                     # Entry point, dependency verification & healthchecks
├── voice_assistant.py          # Main conversation orchestrator
├── dashboard.py                # Real-time desktop HUD & telemetry interface
├── router.py                   # 6-Tier 0ms Hybrid Intent Router
├── agent.py                    # Plan-guided vision automation (LLaVA + PyAutoGUI)
├── brain.py                    # LLaMA 3.1 conversational engine & memory extractor
├── memory.py                   # Long-term semantic & persistent task memory
├── computer.py                 # Direct Windows OS actions & app launcher
├── speech.py                   # Edge Neural TTS engine with barge-in support
├── voice.py                    # Multilingual Whisper transcription engine
├── wake_word.py                # 'Hey Jarvis' / 'Alexa' openWakeWord detector
├── test_router.py              # Automated 12-test regression suite
├── requirements.txt            # Python dependencies
│
├── services/                   # Modular deterministic services
│   ├── system.py               # Hardware telemetry & process monitor
│   ├── weather.py              # Zero-API-key live global weather
│   ├── files.py                # File finder & Downloads organizer
│   ├── reminders.py            # Background timer & reminder watcher
│   └── web_search.py           # DuckDuckGo & Wikipedia knowledge lookup
│
├── memory/                     # Persistent JSON stores
│   ├── semantic_memory.json    # User facts & preferences
│   ├── task_memory.json        # Active ongoing project states
│   └── reminders.json          # Scheduled alarms & timers
│
└── logs/                       # Rotating audit logs
    └── agent.log               # Timestamped vision agent action history
```

---

## 🚀 Quick Start Guide

### Prerequisites
1. **Python 3.10+** (Tested on Python 3.11, 3.12, 3.14)
2. **[Ollama](https://ollama.com)** installed and running:
   ```bash
   ollama pull llama3.1
   ollama pull llava:7b
   ```

### Installation
```bash
# Clone the repository
git clone https://github.com/your-username/Jarvis-AI.git
cd Jarvis-AI

# Install dependencies
pip install -r requirements.txt
```

### Running Jarvis
```bash
# Start the Voice Assistant
python main.py

# (Optional) Open the Live Telemetry HUD in a separate window
python dashboard.py
```

---

## 🧪 Automated Testing
Run the comprehensive regression test suite:
```bash
python test_router.py
```

---

## 🛡️ Safety & Controls
* **Emergency Vision Stop:** Push mouse cursor to the **top-left corner of the screen** to immediately abort any automation.
* **Power Confirmation:** Shutdown/Restart requires explicit confirmation (*"Yes shutdown"* or *"Cancel"*), expiring automatically after 30 seconds.
* **Audit Trail:** Step-by-step model decisions are logged to `logs/agent.log` with automatic 2MB rotation.
