# Nova — Personal AI Operating System

> **Vision**: A local, modular personal AI operating system. Nova understands you, retains long-term persistent memory, controls local apps and devices, and runs 100% locally on your computer.

---

## Architecture Blueprint

```
           NOVA ENGINE (MacBook Server + Cross-Platform Control)
                                  │
                  Voice Controller & Sci-Fi HUD
                    (Wake Word: "Nova")
                                  │
                     FastAPI & WebSocket Stream
                                  │
                       Ollama / Local LLM
                                  │
   ┌──────────────────────────────┼──────────────────────────────┐
   │                              │                              │
Memory Engine (RAG)           Plugin Engine                 Voice Engine
   │                              │                              │
SQLite Vector Database        Desktop Control (macOS)       macOS Native TTS (`say`)
Semantic Embeddings           Windows Control (Remote)      Web Speech Recognition (STT)
Cosine Similarity Search      - Remote PowerShell           Barge-In Interrupt Handler
                              - App Launch & Quit
                              - Power (Lock/Sleep/Reboot)
                              File Search & App Launcher
                              Terminal Execution & Weather
```

---

## 🗺️ Phases Roadmap

- [x] **Phase 1 — Core Brain & Architecture** (Local LLM, WebSocket streaming, memory database, modular plugin engine, futuristic HUD UI).
- [x] **Phase 2 — Voice Engine** (Hands-free wake word, streaming speech synthesis, mic listener, barge-in interrupt).
- [x] **Phase 3 — Extended Memory** (Semantic embeddings vector search, project contextualization, RAG drawer).
- [x] **Phase 4 — Computer & Cross-Platform Control** (macOS & Windows Desktop Remote Control, PowerShell execution, app launch/quit, lock/sleep/reboot).
- [x] **Phase 5 — Personal Knowledge Engine** (local PDF/Markdown/text indexing and semantic search).
- [ ] **Phase 6 — Home Automation** (Alexa, smart lights, local soundbar integration).
- [ ] **Phase 7 — Vision Engine** (Screen OCR, real-time error diagnosis from screenshot).
- [ ] **Phase 8 — Daily Briefing Assistant** (Calendar, unread notification summary, morning agenda).
- [ ] **Phase 9 — Multi-Agent Collaboration** (Specialized sub-agents: Researcher, Programmer, Planner).
- [ ] **Phase 10 — Autonomous Execution** (End-to-end task execution with user confirmation).
- [ ] **Phase 11 — Habit Learning Engine** (Transparent activity tracking & recommendations).
- [ ] **Phase 12 — Custom Personal AI OS** (Universal Voice/Text/Camera command interface).

---

## ⚡ Quick Start

### 1. Requirements
- Python 3.9+
- Node.js 18+ & npm
- [Ollama](https://ollama.com/) (recommended model: `ollama run qwen2.5` or `ollama run llama3.2`)

### 2. One-Click Launch
```bash
./start.sh
```

- **Backend API**: `http://localhost:8000` (API Docs: `http://localhost:8000/docs`)
- **HUD Interface**: `http://localhost:3000`

### Personal Knowledge Engine

Use the **Personal Knowledge** panel in the HUD to enter the path to a local `.pdf`, `.md`, `.markdown`, or `.txt` file, then index it. Search finds relevant sections across the documents stored locally in Nova's SQLite database. Re-index a document after editing it.

---

## 💻 Controlling Your Windows Desktop

1. Copy `windows_satellite.py` to your Windows PC.
2. Run it on Windows: `python windows_satellite.py`
3. Enter your Windows PC IP address in the **WINDOWS REMOTE CONTROL** drawer in Nova's HUD.
4. Try asking Nova:
   - *"Open Chrome on Windows"*
   - *"Run PowerShell Get-Process on Windows"*
   - *"Lock Windows"*
