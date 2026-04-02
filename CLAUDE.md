# nOS — Claude Code Instructions

## What this project is
nOS is an AI-native OS framework where a local LLM is the interface. Voice or text in, system actions out. No cloud. No subscriptions. Runs entirely on consumer hardware (Arch Linux, RTX 4060).

The open source core drives grassroots adoption. The startup play is the infrastructure layer.

## How to work on this project
- This is a full production product. No shortcuts, no loose ends, no "good enough for now".
- Every feature must be fully implemented, tested, and working before moving on.
- The goal is for nOS to genuinely replace the user's daily OS. Build to that standard.
- The Sway GUI (TTY1) is the OS shell — nOS runs inside foot terminal on startup.
- Always test with the actual Ollama + LLaMA pipeline, not mocks.
- Run commands directly — sudo NOPASSWD is configured for Claude.
- Handle edge cases. No handler should silently fail or only work on the happy path.

## Current build state
- **Phase 1 (Core):** DONE — intent engine, action router, 8 handlers
- **Phase 2 (Voice + Memory):** DONE — Whisper STT (CPU), VAD, wake word (hey_jarvis), ChromaDB vector memory
- **Phase 3 (Bare Metal + Sway GUI):** DONE — Sway on TTY1, foot terminal, nOS auto-launches on boot
- **Milestone 5 (Polish + Demo):** IN PROGRESS

## Key files
- `main.py` — entry point, ASCII banner, color output, readline history, timing
- `intent_engine.py` — text → Ollama LLaMA 3 → JSON intent, retry + fallback
- `action_router.py` — routes intents to handlers
- `memory_store.py` — ChromaDB vector memory at `~/.nos/memory/`
- `voice_input.py` — mic → Whisper small (CPU) → text
- `wake_word.py` — openWakeWord hey_jarvis, threshold 0.5
- `config.py` — credentials (Spotify, Discord, YouTube, email) — currently empty
- `handlers/` — 8 action handlers (app, system, file, web, install, data, message, media)
- `handlers/wayland_sandbox.py` — `swaymsg exec <binary>` for GUI apps
- `nos-bar.sh` — Sway status bar script (wifi, battery, volume, time)
- `~/.config/sway/config` — Sway WM config

## Environment
- **Machine:** Acer Predator Neo, Arch Linux bare metal, RTX 4060 8GB, 2560x1440
- **Python:** 3.14, venv at `~/nOS/venv/`
- **Ollama:** `/usr/local/bin/ollama`, model `llama3:latest`
- **Run manually:** `cd ~/nOS && source venv/bin/activate && python3 main.py`
- **Run normally:** Log into TTY1 — Sway auto-starts, nOS launches in foot
- **Reload Sway config:** `Super+Shift+C` from within Sway
- **TTY switching:** `Ctrl+Alt+F2` → TTY2, `Ctrl+Alt+F1` → back to Sway

## Known gaps
- `config.py` credentials are empty — Spotify, Discord, email won't work until filled
- Wake word model downloads ~50MB on first `always-on` run

## Supporting files
- `.claude/tasks.md` — current task list
- `.claude/problems.md` — problems log
- `.claude/memory.md` — session memory

---

# Product Requirements Document (PRD)

> **Mission:** Put a fully capable, private local AI in every household. No cloud dependency, no Big Tech subscription, no mercy. Every person deserves an AI that runs on *their* hardware, answers to *them*, and doesn't phone home to OpenAI, Anthropic, or Google.

---

## 1. Problem Statement

Everyday people are completely dependent on Big Tech AI — Claude, ChatGPT, Gemini — to do anything intelligent with their computers. They pay subscription fees, surrender their data, and lose access the moment the internet goes down or a company changes its pricing. There is no alternative that is fully local, runs on consumer hardware, and replaces the need for a GUI entirely.

On top of that, consumer operating systems (Windows, macOS) actively work against local LLM performance. GPU VRAM is stolen by display compositors and background telemetry. There is no memory governor. Model switching requires killing and restarting processes manually. The OS was never designed with AI inference as a first-class citizen.

nOS fixes both problems at once.

---

## 2. Product Vision

nOS is an AI-native operating system framework where a local LLM *is* the interface. The user speaks or types. The AI understands intent and executes system actions. No GUI by default. No cloud. No subscriptions. Just a local AI that owns your machine on your behalf.

As a developer framework, nOS is the foundation other builders use to create AI-native applications and experiences on top of Linux. The open source core drives grassroots adoption. The startup play is the infrastructure layer.

---

## 3. Core Architecture

```
User (voice / text)
        ↓
AI Intent Engine  ←→  Context & Memory Store
        ↓
System Action API
        ↓
Arch Linux Kernel
        ↓
Hardware (RTX 4060 · CPU · RAM · NVMe)
        ↓
Legacy Sandbox (Wayland — only when forced)
```

**Stack:** Python · Ollama · LLaMA 3 8B (default) · Whisper (STT) · Arch Linux (bare metal) · RTX 4060 8GB VRAM

---

## 4. Why Arch Linux (Not an App)

- **Bare metal VRAM:** No display compositor overhead. RTX 4060 gives ~7.8GB usable vs ~6.5GB on Windows.
- **Memory governor:** nOS controls what runs, when, and how much VRAM each process gets.
- **Model hot-swapping:** Model manager is a core system service — not a user-space app.
- **Zero background interrupts:** Nothing runs on that machine unless nOS allows it.
- **Inference determinism:** Consistent token throughput because no OS noise.
- **Boot-level identity:** nOS is what the user sees when the machine powers on — not an app inside another OS.

---

## 5. Target Users

| Phase     | User                      | Need                                    |
|-----------|---------------------------|-----------------------------------------|
| v0.1–v0.2 | Developer / builder       | Proof of concept, early feedback        |
| v0.5      | Power user / Linux enthusiast | Installable, daily-driveable        |
| v1.0      | Open source community     | Full distro, extensible framework       |
| v2.0+     | General consumer          | Household AI device replacement         |

---

## 6. Product Phases

### Phase 1 — Cave Prototype (v0.1) — DONE
All 8 capabilities working end-to-end on bare metal Arch Linux.

### Phase 2 — Voice + Memory (v0.2) — DONE
Whisper STT, wake word, ChromaDB vector memory, improved intent parsing.

### Phase 3 — Bare Metal + Sway GUI (v0.5) — DONE
Boots directly into nOS on TTY1. Sway as OS shell. Wayland sandbox for GUI apps.

### Phase 4 — Open Source Launch + Community (v1.0) — NEXT
- Full nOS distro — clean installer, works on compatible hardware
- Plugin marketplace — community-built action handlers
- Multi-model routing — intent engine selects best model per task
- Developer SDK — Python API for building nOS extensions
- Privacy dashboard — zero telemetry, local data only
- Community: GitHub, Discord, docs site
- **Go-to-market:** 2-min demo video → public GitHub launch → HN/Reddit/Twitter
- **Targets:** 500 GitHub stars in 30 days, 50 active community members, begin VC conversations

### Phase 5 — Startup & Scale (v2.0+)
Seed raise ($3–5M). nOS Cloud Sync (opt-in). Hardware Partner Program. Enterprise tier. Mobile companion.

---

## 7. Technical Constraints & Risks

| Risk | Mitigation |
|------|------------|
| LLaMA 3 8B too slow | Q5 quant on RTX 4060 = 60-80 tok/sec. Fallback: 3B model for quick commands |
| Linux hardware compatibility | Start with Predator Neo only. Expand at v1.0 |
| Intent parsing accuracy | Prompt engineering + JSON mode |
| Wayland sandbox complexity | Treat as last resort. API-first for all major apps |

---

## 8. Competitive Landscape

| Product        | Cloud Dependent | GUI Required | Local LLM | Consumer Hardware |
|----------------|-----------------|--------------|-----------|-------------------|
| Humane CosmosOS | Yes            | No           | No        | No                |
| Warmwind       | Yes             | Yes          | No        | No                |
| AIOS           | Yes             | Yes          | No        | No                |
| **nOS**        | **No**          | **No**       | **Yes**   | **Yes**           |

**The gap:** No one has inverted the model. Every competitor keeps GUI as foundation and layers AI on top. nOS makes local AI the default surface.

---

## 9. Success Metrics

| Phase | Metric              | Target                  |
|-------|---------------------|-------------------------|
| v0.1  | Demo video views    | 10K+                    |
| v0.2  | Voice accuracy      | >90% on common commands |
| v0.5  | External installs   | 50+ devs running nOS    |
| v1.0  | GitHub stars        | 500 in 30 days          |
| v1.0  | Community members   | 50+ active              |
| v2.0  | Seed raise          | $3–5M                   |
