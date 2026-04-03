# nOS Architecture

## Overview

nOS is an AI-native OS framework where a local LLM is the interface. The user speaks or types — the system understands intent and executes system actions. No GUI. No cloud. No subscriptions.

The architecture is built around a single flow:

```
Feed → Core → Grid → Chips
```

Human intent in. Machine action out. Everything in the system is a named, discrete component that can be understood, swapped, or extended independently.

---

## Component Glossary

### Feed
**The input layer.** Accepts voice and text from the user. Voice goes through Whisper STT + VAD + wake word detection before reaching the Core. Text arrives directly.

- Current implementation: `voice_input.py`, `wake_word.py`, `main.py` (text loop)
- The Feed does not interpret — it only delivers raw input to the Core.

---

### Core
**The intent engine.** Reads raw input from the Feed and shapes it into a structured intent — a JSON object that describes what the user wants and how to do it.

- Powered by a local LLM (LLaMA 3 via Ollama)
- Fast path: regex short-circuits for unambiguous commands (zero LLM cost)
- Falls back from 3B → 8B model if needed
- Current implementation: `intent_engine.py`

---

### Grid
**The router.** Receives a structured intent from the Core and dispatches it to the correct Chip. Handles multi-step intents (arrays of actions) sequentially.

- Maps intent action keys to Chip handlers
- Normalizes ambiguous sub-actions back to their parent Chip
- Current implementation: `action_router.py`

---

### Chips
**Action modules.** Each Chip owns a domain and knows how to execute actions within it. Chips are discrete, swappable, and independently testable.

Current Chips:

| Chip | Domain | Status |
|------|--------|--------|
| `app` | Launch, close, detect running apps | Done |
| `system` | Volume, brightness, wifi | Done |
| `file` | Search, create, delete, move, rename | Done |
| `web` | Search, browser fallback | Done |
| `install` | pacman, yay, flatpak | Done |
| `media` | Spotify, YouTube playback | Blocked (credentials) |
| `message` | Discord, email | Blocked (credentials) |
| `data` | Email read, calendar | Blocked (credentials) |

- Current implementation: `handlers/` directory

---

### Fragments
**Sub-capabilities inside a Chip.** The smallest discrete unit of behavior. A Chip is composed of Fragments — each Fragment handles one specific action type within the Chip's domain.

Example: the `system` Chip contains Fragments for `volume`, `brightness`, and `wifi`. Each Fragment is independently testable and replaceable.

---

### Gels
**Light extensions that bond onto a Chip.** A Gel adds specific capability to a Chip without changing its core behavior. Gels are composable — a Chip can have multiple Gels loaded.

Example: the `media` Chip with a `spotify` Gel and a `youtube` Gel. Swap the Spotify Gel for a Tidal Gel without touching the Chip.

---

### Mods
**Heavy modifications.** A Mod reshapes how a Chip or Gel behaves. Where a Gel adds capability, a Mod can override, replace, or fundamentally alter behavior.

Example: a `mock` Mod on the `media` Chip that intercepts all actions and returns test responses — used for development without credentials.

---

### Spool
**Persistent memory.** Stores context across interactions using vector embeddings (ChromaDB). The Core uses the Spool to resolve references ("it", "that file", "do that again") and maintain session state.

- Current implementation: `memory_store.py`
- Storage: `~/.nos/memory/`

---

### Rig
**System configuration.** Declares which Chips are loaded, which Gels are bonded to each Chip, and which Mods are active. The Grid reads the Rig on boot (and on reload) to assemble the live system.

- Not yet implemented — currently hardcoded in `action_router.py` and `intent_engine.py`
- Target format: `nos.rig` (TOML)

---

## Full System Flow

```
User (voice or text)
        │
        ▼
     [Feed]
  voice_input.py
  wake_word.py
        │
        ▼
     [Core]
  intent_engine.py
  LLaMA 3 via Ollama
  fast path (regex)
        │
        ▼  structured intent (JSON)
     [Grid]
  action_router.py
        │
        ▼
    [Chip]  ←─── Gels (bonded extensions)
  handlers/        └── Mods (behavioral overrides)
     │
     ├── Fragments (sub-capabilities)
     │
     ▼
  System action
  (launch app, set volume, connect wifi, etc.)
        │
        ▼
   ← response string → main.py → terminal output
        │
        ▼
     [Spool]
  memory_store.py
  (context stored for next interaction)
```

---

## Rig File (Target Design)

```toml
# nos.rig — system configuration

[core]
model_fast = "llama3.2:3b"
model_full = "llama3"
voice      = true

[chips]
enabled = ["app", "system", "file", "web", "install", "media", "message", "data"]

[chips.media]
gels = ["spotify", "youtube"]

[chips.message]
gels = ["discord", "email"]

[chips.data]
gels = ["email", "calendar"]
```

Loading a new Chip: add it to `enabled`. Unload: remove it. No code changes. No restart (on `nos reload`).

---

## Extension Hierarchy

```
nOS
├── Feed          ← perceives the user
├── Core          ← understands intent
├── Grid          ← routes intent
├── Spool         ← remembers context
├── Rig           ← configures everything
└── Chips         ← execute actions
     ├── Fragments ← sub-capabilities within a Chip
     └── Gels      ← bonded extensions
          └── Mods ← behavioral overrides
```

---

## Naming Reference

| Name | Type | One-liner |
|------|------|-----------|
| Feed | Layer | Raw input from the user |
| Core | Engine | Intent parsing via local LLM |
| Grid | Router | Dispatches intent to Chips |
| Chip | Module | Domain action handler |
| Fragment | Sub-unit | Smallest capability inside a Chip |
| Gel | Extension | Light capability bonded onto a Chip |
| Mod | Override | Heavy behavioral modification |
| Spool | Memory | Persistent vector context store |
| Rig | Config | Declares the loaded system |
