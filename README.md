# nOS

An AI-native OS layer for bare-metal Arch Linux. Headless, no GUI. You type or
speak a command; a local LLaMA 3 model parses it into a structured JSON intent; a
router dispatches that intent to one of a dozen action handlers that touch the
real system — open an app, change the volume, move a file, search the web, send a
message.

The thesis it was testing: **AI is the default surface, the UI is the exception.**
Instead of a desktop you drive with a mouse, the model is the shell. This repo is
the result of that experiment, archived at v0.2. It ran on my machine.
It is not maintained and it does not run on Windows or macOS.

**Status:** archived at v0.2. Phase 3 (boot-as-systemd-service, model manager,
demo video) was cancelled by decision, not blocked. The "why archived" section
below is the honest version and is the point of this README.

---

## Example commands

What using it looks like. Each line is a typed command and the JSON intent it
produces (drawn from the actual few-shot examples the chips ship with):

```text
# Regex fast path — never touches the LLM:
set volume to 40
  → {"action": "system_settings", "setting": "volume", "action_type": "set", "value": 40}

open firefox
  → {"action": "open_app", "target": "firefox"}

# LLM path — parsed by the model:
what emails do I have
  → {"action": "email_read"}

# Multi-step — one command, a list of intents run in order:
create a file called notes.txt and move it to documents
  → [{"action": "file_create", "name": "notes.txt", "type": "file"},
     {"action": "file_move", "src": "~/notes.txt", "dest": "~/Documents/notes.txt"}]

# Reference resolution — "it" is resolved from session history:
move it to documents          # after the create above
  → {"action": "file_move", "src": "~/notes.txt", "dest": "~/Documents/notes.txt"}

# Search:
search for arch linux wiki
  → {"action": "web_search", "query": "arch linux wiki"}
```

There is no screen recording: the machine this ran on has been wiped and the
setup is not reproducible. The commands above are the honest substitute.

---

## Architecture

The command path, from wake word to execution:

```mermaid
flowchart TD
    A["Voice: 'Hey Jarvis'<br/>(openWakeWord)"] --> B
    T["Text: typed at REPL"] --> C
    B["Record until silence<br/>(VAD endpointing)"] --> W["Whisper STT<br/>(CPU)"]
    W --> C["parse_intent()"]
    C --> D{"Regex fast path<br/>matches?"}
    D -- yes --> R["Intent dict<br/>(no LLM call)"]
    D -- no --> M["Ollama chat<br/>llama3.2:3b, fallback llama3"]
    Mem["ChromaDB memory<br/>recall(), injected into prompt"] -.-> M
    M --> J["_extract_json:<br/>parse / array regex / object regex"]
    J -- fail --> RT["_retry_parse:<br/>one strict re-prompt"]
    RT --> R
    J -- ok --> R
    R --> G["route() / grid"]
    G --> H["Chip handler<br/>(app, file, system, web, ...)"]
    H --> S["System action<br/>subprocess / HTTP / filesystem"]
    H --> Save["memory save()<br/>+ session history"]
```

### Components

| File | Role |
|------|------|
| `main.py` | REPL loop, banner, color output, session history, focus mode, `mic` / `always-on` entry points |
| `core/core.py` | Intent engine. Regex fast path, then Ollama. Builds the system prompt from enabled chips. JSON extraction + one retry |
| `core/grid.py` | Action router. Maps `action` strings to chip handlers, runs multi-step lists, catches handler exceptions |
| `core/spool.py` | ChromaDB vector memory at `~/.nos/memory/`. Best-effort save/recall, self-heals a corrupt store |
| `core/feed.py` | Voice input. Whisper STT (CPU), RMS-based VAD endpointing, openWakeWord (`hey_jarvis`) |
| `nos.rig` | TOML config listing enabled chips. Loaded at boot to build both the router and the prompt |
| `chips/*` | Action handlers, one per app/domain: `app`, `system`, `file`, `web`, `install`, `spotify`, `youtube`, `discord`, `email`, `calendar`, `firefox` |
| `chips/system/fragments/*` | `volume`, `brightness`, `wifi` primitives behind the `system` chip |
| `chips/app/wayland.py` | Launches GUI binaries into the running Sway session via `swaymsg exec` |
| `config.py` | Credentials (email, Discord, Spotify, YouTube). Git-ignored. See `config.example.py` |

Chips are the unit of extension. A chip is a Python module that exports
`CAPABILITIES` (the action names it handles), `EXAMPLES` (few-shot lines added to
the system prompt), and a `handle(intent)` function. Enable one by adding its name
to `nos.rig` — the router and prompt rebuild from that list at boot, no code
changes.

> **Naming note:** early git history used a `handlers/` + `intent_engine.py` +
> `memory_store.py` layout. The shipped code uses `chips/` + `core/`
> (`core.py` / `grid.py` / `feed.py` / `spool.py`); if any leftover doc still
> refers to the old names, the code is authoritative.

---

## Stack and hardware

- **OS:** Arch Linux, bare metal. Sway as the window manager for the rare GUI app.
- **Runtime:** Python 3.14, Ollama.
- **Models:** `llama3.2:3b` for the fast path, `llama3` (8B) as fallback.
- **Voice:** OpenAI Whisper (`small`, CPU), openWakeWord, `sounddevice` / PortAudio.
- **Memory:** ChromaDB.

### VRAM floor

LLaMA 3 8B at Q4 is about 4.7 GB of weights. KV cache costs roughly 128 KB per
token, so an 8K context adds ~1 GB, landing around **5.7 GB just for the model at
8K context.** Add the desktop/browser and you want **6–8 GB of dedicated VRAM as a
practical floor.** This is a floor, not a slope: below it the model fails to load
or gets killed rather than running slowly. My card was an RTX 4060 8GB.

> These numbers are back-of-envelope from model size and KV-cache math, not
> measured on this machine. Treat them as an order-of-magnitude floor, not a
> benchmark. No throughput or accuracy numbers in this repo were measured.

---

## Why this is archived at v0.2

Four findings. Mostly not bugs — properties of the design — though (c) turned up
one suspected bug while I was writing this. Any one is survivable; together they
say the deployment model is wrong for a desktop.

### a) There is a latency floor around 3 seconds per voice command

Rough per-stage budget for a spoken command:

| Stage | ~Time |
|-------|------:|
| Wake word detection | 0.15s |
| VAD trailing-silence endpointing | 0.7s |
| Whisper transcription (CPU) | 1.2s |
| LLM prefill + JSON generation | 0.9s |
| Execution | 0.2s |
| **Total** | **~3.1s** |

The VAD segment is structural. You cannot transcribe until you know the speaker
stopped, and you cannot know that without waiting out a window of silence.
Shorten the window and you clip people mid-sentence. So for any command a user can
type faster than they can say it — and that is most commands — this is
permanently slower than a keypress. Voice earns its latency only when hands and
eyes are already busy.

And here the implementation indicts itself. I put a regex fast path in front of
the LLM ([core/core.py:116](core/core.py#L116)) precisely because the common
commands — open, close, volume, brightness, wifi, search, install, find — did not
need a model and were noticeably snappier without one. So the system routes the
frequent cases around the language model and only sends the rare, ambiguous ones
through it. That is the design conceding, in code, that natural language is the
wrong interface for the things people actually do most. I keep coming back to
this in the verdict below.

> The stage numbers above are estimated, not profiled. The REPL does print a
> wall-clock time per command, but a per-stage breakdown was never captured. The
> 3s figure is the voice path specifically; the typed fast path skips Whisper,
> VAD, and (for regex-matched commands) the LLM, and is effectively instant.

### b) Prompt injection reaches an action executor

The router executes model-emitted JSON with full user privileges — that includes
`file_delete`, `pkill`, package install/remove, and sending messages. So any
untrusted text that reaches the model that emits that JSON is a confused-deputy
risk.

In this codebase the live vector is **memory recall.** `core/spool.py`'s
`recall()` pulls past commands *and their results* out of ChromaDB and injects
them into the intent-engine system prompt as "Relevant past commands for
context." Those stored results contain external text (web-search snippets, email
subjects, whatever a prior command surfaced). That text re-enters the prompt that
decides the next action.

To be precise about what is *not* wired up: the email and web chips return their
external text to the *user's screen*, not back into `parse_intent` in the same
turn — so there is no direct "summarize this email → execute" loop today. The
exposure is one hop removed, through memory. But the shape is the same and the
consequence is the same, and the moment you add any "read X, then act on it"
feature the direct loop exists. The only real fix is to hard-separate
retrieval/summarization from action selection — a model that can read untrusted
text must not be the same model whose output is executed.

### c) The intent schema does not scale in context

The system prompt is built by concatenating every enabled chip's `EXAMPLES`. I
measured the shipped configuration: **11 chips, 26 actions, 63 example lines,
1,697 tokens** of system prompt. That cost is paid on **every single command**,
before any recalled memory is added, and it grows linearly — every new capability
makes every command a little more expensive to parse.

> Measured by rebuilding the prompt exactly as `core.core.load()` does (read
> `nos.rig`, concatenate each enabled chip's `EXAMPLES`) and counting with
> tiktoken's `cl100k_base`. LLaMA 3 uses a different tokenizer, so its count will
> be close but not identical — treat 1,697 as accurate to within a few percent,
> not exact. Either way it is well over 1,500 tokens, not the few hundred I'd have
> guessed.

The fix — never built — is the obvious one, and the stack already had the piece
for it: embed the action definitions and retrieve only the top-k relevant tools
for each query. That turns an O(n) prompt into an O(k) one. ChromaDB was already
in the project for memory; pointing it at the tool schemas was a day of work that
never happened.

**A suspected bug that makes this worse, found reading my own code after the
fact.** The Ollama calls never set `num_ctx` ([core/core.py](core/core.py) — the
`options` dict passes only `temperature`). Ollama defaults `num_ctx` low (2048 on
most builds) regardless of what the model supports. If that default was in effect,
then a 1,697-token system prompt plus recalled memory plus session history plus
the user's command was pushing against — and likely past — the context window, and
Ollama silently truncates rather than erroring. That would mean the ChromaDB
memory injection this project was built around was being partly or wholly cut off
for its entire life. It also interacts with the injection risk in (b): if memory
was being truncated, that vector was partly inert. This is **SUSPECTED, never
tested** — the machine no longer exists to confirm it on.

### d) Platform and deployment don't cooperate

Two smaller facts than (a)–(c), grouped because they're both about running a
resident model on a desktop rather than about the intent system itself.

**VRAM contention has no safety valve on the target platform.** On Windows, WDDM
can page GPU allocations out to system RAM under pressure — ugly and slow, but it
degrades. The NVIDIA Linux driver largely cannot. So on Arch, a browser with
hardware acceleration + a compositor + a resident 5 GB model on an 8 GB card
doesn't get slow — something gets an allocation failure and dies, and *which*
process dies depends on allocation order. This is a property of the driver more
than of my code, but it's the platform I chose specifically for clean bare-metal
VRAM, and it's the one with no fallback when VRAM runs out.

**`keep_alive` has no right setting.** Ollama unloads an idle model after about 5
minutes, so an always-on assistant has two options and both are wrong: the default
eats a cold model load (seconds) on most invocations because it sits idle between
commands, while pinning `keep_alive` holds ~5 GB of VRAM permanently for a process
that runs maybe a dozen commands a day. When a config knob has no correct value,
that's the design telling you the deployment model — a resident, always-listening,
local model as the primary interface — is a poor fit for how a desktop is actually
used. (This code sets neither `keep_alive` nor `num_ctx`; the `num_ctx` omission
is the suspected bug in (c).)

---

## What I'd keep, and what I wouldn't

**Transfers to the next thing:**

- **Structured output with schema validation and a retry.** Forcing JSON,
  validating it, and re-prompting once on failure is the right backbone for any
  LLM-to-action system. This part worked.
- **Vector retrieval as a first-class component.** ChromaDB earned its place — the
  right move was to also use it for tool selection (see c), not just memory.
- **The typed intent-router pattern.** `action` string → handler map, handlers
  isolated and individually testable, exceptions caught at the router. Clean.
- **Local inference orchestration.** Model fallback (3B fast, 8B accurate),
  daemon health-check with restart, cold-start handling — all reusable.

**Does not transfer:**

- **The voice pipeline.** Correct implementation, wrong problem for a desktop
  (see the latency floor). Keep it for hands-free contexts only.
- **The OS-specific handlers.** `pacman`, `swaymsg`, `pgrep`, `nmcli`,
  `brightnessctl` — all bound to one Arch + Sway machine. The *pattern* travels;
  this code doesn't.

---

## Thesis verdict

"AI as the default surface" does not hold for the desktop. A GUI is a
random-access, low-latency, high-bandwidth interface, and natural language over
voice is none of those. Voice wins only when hands and eyes are unavailable.

What does hold: **natural language beats a GUI for compositional and ambiguous
tasks** — "move the file I just made into documents," "install that thing I
searched for." But that is an agent operating over a bounded domain, not an
operating system. The unit that survives this experiment is the intent router
over a small, typed action space — not the ambition of replacing the shell.

---

## Setup (Arch / Linux only — unmaintained)

> This targets one machine: Arch Linux, Sway, an NVIDIA GPU with 6–8 GB VRAM,
> Python 3.14. It will not run on Windows or macOS — the voice stack needs
> PortAudio and the handlers shell out to Linux-only tools (`pacman`, `swaymsg`,
> `nmcli`, `pgrep`, `brightnessctl`). Nothing here is maintained.

1. **Install Ollama and pull the models:**
   ```bash
   ollama pull llama3
   ollama pull llama3.2:3b
   ```

2. **Create the venv and install deps:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
   `sounddevice` needs PortAudio (`pacman -S portaudio`). `openai-whisper` pulls
   in torch. The wake-word model (~50 MB) downloads on the first `always-on` run.

3. **Add credentials (optional — only for the API chips):**
   ```bash
   cp config.example.py config.py
   # edit config.py; it is git-ignored
   ```
   Without this, `email` / `discord` / `spotify` / `youtube` return a
   "not configured" message and everything else works.

4. **Run:**
   ```bash
   source venv/bin/activate && python3 main.py
   ```
   Type a command, `mic` for one voice command, `always-on` for the wake-word
   loop, or `exit`.

### Security note

The router executes model-emitted actions — including file deletion, process
kill, and package install/remove — with your user privileges. `file_delete`
prompts for confirmation and refuses `$HOME` and `/`; most other actions do not
prompt. Read section (b) above before pointing this at anything you care about.
