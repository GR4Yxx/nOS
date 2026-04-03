# nOS Architecture

## Overview

nOS is an AI-native OS framework where a local LLM is the interface. The user speaks or types — the system understands intent and executes system actions. No GUI. No cloud. No subscriptions.

The architecture is built around a single flow:

```
Feed → Core → Grid → Chips
```

Human intent in. Machine action out. Everything in the system is a named, discrete component that can be understood, swapped, or extended independently.

---

## Core Principle

**Chips are app-specific.** Each chip owns one application or system domain and declares exactly what it can do — its capabilities. The LLM maps natural language to those capabilities. Chips are independently buildable — a Firefox chip, a Discord chip, a Unity chip, a System chip can each be developed, tested, and shipped without touching the rest of the system.

---

## Component Glossary

### Feed
**The input layer.** Accepts voice and text from the user. Voice goes through Whisper STT + VAD + wake word detection before reaching the Core. Text arrives directly.

- The Feed does not interpret — it only delivers raw input to the Core.
- Current implementation: `core/feed.py`

---

### Core
**The intent engine.** Reads raw input from the Feed and shapes it into a structured intent — a JSON object describing what the user wants and how to do it.

- Powered by a local LLM (LLaMA 3 via Ollama)
- Fast path: regex short-circuits for unambiguous commands (zero LLM cost)
- Builds its system prompt dynamically from loaded chip capabilities at boot
- Falls back from 3B → 8B model if needed
- Current implementation: `core/core.py`

---

### Grid
**The router.** Receives a structured intent from the Core and dispatches it to the correct Chip. Handles multi-step intents (arrays of actions) sequentially.

- Loads routes dynamically from `nos.rig` at boot
- Current implementation: `core/grid.py`

---

### Chips
**App-specific action modules.** Each Chip owns one application or system domain. Chips are discrete, swappable, and independently testable. A chip for any app is possible — Firefox, Discord, Unity, Steam, VS Code, Spotify.

Each Chip declares:
- `NAME` — unique identifier
- `CAPABILITIES` — the actions this chip can perform (its surface area)
- `EXAMPLES` — natural language → intent examples injected into the LLM prompt
- `FOCUSABLE` — whether the chip supports focus mode (direct control context)
- `handle(intent)` — executes a structured intent from the Core
- `handle_raw(text)` *(optional)* — executes direct text commands in focus mode

Current Chips:

| Chip | App / Domain | Capabilities | Status |
|------|-------------|--------------|--------|
| `system` | OS settings | volume, brightness, wifi | Done |
| `app` | App launcher | open, close, detect | Done |
| `file` | Filesystem | search, create, delete, move, rename | Done |
| `web` | Web search | search, browser fallback | Done |
| `install` | Package manager | install, uninstall (pacman/yay/flatpak) | Done |
| `media` | Media playback | play, pause, next, search, volume | Blocked (credentials) |
| `message` | Messaging | send message, discord, email | Blocked (credentials) |
| `data` | Data retrieval | email read, calendar, files | Blocked (credentials) |
| `firefox` | Firefox browser | open tab, close tab, navigate, click, run JS, read page | Planned |
| `discord` | Discord app | open chat, send message, call, join server | Planned |

- Current implementation: `chips/` directory

---

### Capabilities
**What a chip can do.** The declared action surface of a chip — the full set of operations it can perform within its app or domain. Capabilities are how a chip communicates its surface area to the Grid and the Core.

- The Core uses a chip's capabilities to teach the LLM what actions are available
- The Grid uses them to build the routing table
- Each capability maps to a named action key (e.g. `firefox_click`, `discord_send`)

Example — Firefox chip capabilities:
```
open_tab       close_tab      navigate        go_back
go_forward     reload         click_element   run_js
read_page      scroll         find_on_page    get_network_calls
```

Example — Discord chip capabilities:
```
open_chat      send_message   call_user       join_server
read_messages  set_status     mute            deafen
```

---

### Focus Mode
**Direct chip control.** When focused on a chip, nOS switches context — the prompt changes, the LLM gets chip-specific context, and simple commands hit a chip-local fast path without full LLM parsing.

```
nOS › focus firefox
firefox › new tab
firefox › go to github.com
firefox › click the subscribe button    ← LLM maps this to firefox_click
firefox › exit
nOS ›
```

- Simple commands (new tab, go back) → chip fast path, no LLM cost
- Complex commands (click X, find Y, scroll to Z) → LLM with chip context injected
- `exit` / `back` / `nOS` returns to normal mode
- Declared per chip with `FOCUSABLE = True`

---

### Gels
**Light extensions that bond onto a Chip.** A Gel adds specific capability to a Chip without changing its core behavior. Gels are composable — a Chip can have multiple Gels loaded.

Example: a `firefox` chip with a `ublock` Gel that adds ad-blocking control capabilities.

---

### Mods
**Heavy modifications.** A Mod reshapes how a Chip or Gel behaves — overrides, replaces, or fundamentally alters behavior.

Example: a `headless` Mod on the `firefox` chip that routes all browser actions through a non-GUI Firefox instance.

---

### Spool
**Persistent memory.** Stores context across interactions using vector embeddings (ChromaDB). The Core uses the Spool to resolve references ("it", "that file", "do that again") and maintain session state.

- Current implementation: `core/spool.py`
- Storage: `~/.nos/memory/`

---

### Rig
**System configuration.** Declares which Chips are loaded, which Gels are bonded to each Chip, and which Mods are active. The Grid reads the Rig on boot to assemble the live system.

- Current implementation: `nos.rig` (TOML)

---

## Full System Flow

```
User (voice or text)
        │
        ▼
     [Feed]              ← core/feed.py
  Whisper STT
  wake word
        │
        ▼
     [Core]              ← core/core.py
  LLaMA 3 via Ollama
  fast path (regex)
  chip EXAMPLES injected into prompt
        │
        ▼  structured intent (JSON)
     [Grid]              ← core/grid.py
  routes to chip by action key
        │
        ▼
    [Chip]               ← chips/<name>/
  app-specific handler
     │
     ├── Capabilities    ← what this chip can do
     ├── Gels            ← bonded extensions
     └── Mods            ← behavioral overrides
        │
        ▼
  App action executed
  (browser navigates, message sent, volume set, etc.)
        │
        ▼
   response → terminal output
        │
        ▼
     [Spool]             ← core/spool.py
  context stored for next interaction
```

---

## Focus Mode Flow

```
User: "focus firefox"
        │
        ▼
  nOS switches context → prompt becomes "firefox › "
        │
  ┌─────┴──────────────────────────┐
  │  Simple command ("new tab")    │  Complex command ("click subscribe")
  │          ↓                     │          ↓
  │  chip fast path                │  Core (LLM, firefox context)
  │  no LLM cost                   │          ↓
  │          ↓                     │  firefox_click intent
  └─────┬──────────────────────────┘
        │
        ▼
  Firefox chip executes
```

---

## Rig File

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

---

## Extension Hierarchy

```
nOS
├── Feed              ← perceives the user
├── Core              ← understands intent
├── Grid              ← routes intent
├── Spool             ← remembers context
├── Rig               ← configures everything
└── Chips             ← app-specific action modules
     ├── Capabilities ← what the chip can do
     ├── Gels         ← bonded extensions
     └── Mods         ← behavioral overrides
```

---

## Naming Reference

| Name | Type | One-liner |
|------|------|-----------|
| Feed | Layer | Raw input from the user (voice or text) |
| Core | Engine | Intent parsing via local LLM |
| Grid | Router | Dispatches intent to Chips |
| Chip | Module | App-specific action handler |
| Capability | Action unit | One thing a Chip can do |
| Focus Mode | Context switch | Direct chip control, chip-local fast path |
| Gel | Extension | Light capability bonded onto a Chip |
| Mod | Override | Heavy behavioral modification |
| Spool | Memory | Persistent vector context store |
| Rig | Config | Declares the loaded system |
