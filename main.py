#!/usr/bin/env python3
"""
nOS — AI-native OS framework
Text in → LLaMA 3 8B → system actions out. No GUI.
"""
import re
import sys
import time
import readline  # enables up-arrow command history
from termcolor import colored

from core.core import parse_intent, load as core_load
from core.grid import route, load as grid_load
from core.feed import listen, listen_for_wake_word
from core.spool import save as memory_save, recall as memory_recall

# Boot: load chips and build prompt from nos.rig
grid_load()
core_load()

# Focus mode state — None = normal nOS mode, module = focused chip
_focused_chip = None

BANNER = r"""
  ███╗   ██╗ ██████╗ ███████╗
  ████╗  ██║██╔═══██╗██╔════╝
  ██╔██╗ ██║██║   ██║███████╗
  ██║╚██╗██║██║   ██║╚════██║
  ██║ ╚████║╚██████╔╝███████║
  ╚═╝  ╚═══╝ ╚═════╝ ╚══════╝
"""

ACTION_COLORS = {
    "open_app":        "cyan",
    "close_app":       "cyan",
    "system_settings": "yellow",
    "file_search":     "blue",
    "file_create":     "blue",
    "file_delete":     "red",
    "file_move":       "blue",
    "web_search":      "magenta",
    "install_app":     "green",
    "get_data":        "cyan",
    "send_message":    "yellow",
    "media_control":   "magenta",
    "firefox_open":    "green",
    "firefox_tab_new": "green",
    "firefox_tab_close": "yellow",
    "firefox_navigate": "green",
    "firefox_back":    "cyan",
    "firefox_forward": "cyan",
    "firefox_reload":  "cyan",
    "firefox_find":    "magenta",
    "firefox_click":   "yellow",
    "firefox_read":    "blue",
    "unknown":         "red",
}

_FOCUS_EXIT_WORDS = {"exit", "back", "nOS", "nos", "quit focus", "exit focus", "leave"}


def print_banner():
    print(colored(BANNER, "cyan"))
    print(colored("  AI-native OS  ·  LLaMA 3 8B  ·  fully local", "white"))
    print(colored("  type a command, 'mic' for voice, 'always-on' for wake word, or 'exit' to quit\n", "dark_grey"))


def print_result(intent: dict, result: str, elapsed: float):
    action = intent.get("action", "unknown")
    color = ACTION_COLORS.get(action, "white")
    lines = result.strip().split("\n")

    print()
    print(colored(f"  [{action}]", color, attrs=["bold"]) + "  " + colored(lines[0], "white"))
    for line in lines[1:]:
        print(colored(f"  {line}", "white"))
    print(colored(f"  {elapsed:.2f}s", "dark_grey"))
    print()


def run_always_on(session_history: list):
    print(colored("  Always-on mode active. Say 'Hey Jarvis' to give a command. Ctrl+C to exit.\n", "cyan"))
    try:
        while True:
            if not listen_for_wake_word():
                print(colored("  always-on unavailable — mic not found.\n", "red"))
                return
            user_input = listen()
            if not user_input:
                continue
            print(colored("  thinking...", "dark_grey") + "               ", end="\r")
            t0 = time.time()
            context = memory_recall(user_input)
            intents = parse_intent(user_input, context, session_history)
            result = route(intents)
            elapsed = time.time() - t0
            _update_session(session_history, user_input, intents, result)
            memory_save(user_input, intents if isinstance(intents, dict) else intents[0], result)
            print_result(intents if isinstance(intents, dict) else intents[0], result, elapsed)
    except KeyboardInterrupt:
        print(colored("\n  Exiting always-on mode.\n", "dark_grey"))


def _update_session(session_history: list, user_input: str, intents, result: str):
    action = intents.get("action", "?") if isinstance(intents, dict) else "+".join(i.get("action", "?") for i in intents)
    entry = f'"{user_input}" → {action}: {result[:100]}'
    session_history.append(entry)
    if len(session_history) > 5:
        session_history.pop(0)


def _get_prompt() -> str:
    """Return the input prompt based on focus state."""
    if _focused_chip is not None:
        return colored(f"{_focused_chip.NAME} › ", "green", attrs=["bold"])
    return colored("nOS › ", "cyan", attrs=["bold"])


def _try_enter_focus(user_input: str) -> bool:
    """
    If the user typed 'focus <chip>' or '<chip> mode', enter focus on that chip.
    Returns True if focus was entered.
    """
    global _focused_chip
    m = re.match(r"^focus\s+(\w+)$|^(\w+)\s+mode$|^(\w+)\s+focus$", user_input.strip(), re.I)
    if not m:
        return False
    chip_name = (m.group(1) or m.group(2) or m.group(3)).lower()
    try:
        import importlib
        chip = importlib.import_module(f"chips.{chip_name}")
        if not getattr(chip, "FOCUSABLE", False):
            print(colored(f"\n  '{chip_name}' chip is not focusable.\n", "red"))
            return True
        _focused_chip = chip
        print(colored(f"\n  Switched to {chip_name} › mode. Type 'exit' to return to nOS.\n", "green"))
        return True
    except ImportError:
        print(colored(f"\n  No chip named '{chip_name}' found.\n", "red"))
        return True


def _handle_focused(user_input: str, session_history: list):
    """Route a command through the focused chip's fast path, then LLM if needed."""
    global _focused_chip

    # Fast path
    fast_result = _focused_chip.handle_raw(user_input)
    if fast_result is not None:
        print()
        print(colored(f"  {fast_result}", "white"))
        print()
        return

    # LLM path with chip context
    print(colored("  thinking...", "dark_grey") + "               ", end="\r")
    t0 = time.time()
    context = memory_recall(user_input)
    intents = parse_intent(user_input, context, session_history)
    result = route(intents)
    elapsed = time.time() - t0
    _update_session(session_history, user_input, intents, result)
    memory_save(user_input, intents if isinstance(intents, dict) else intents[0], result)
    print_result(intents if isinstance(intents, dict) else intents[0], result, elapsed)


def run():
    """Main REPL loop: read a line, parse to intent, route, print, remember.

    Handles the special inputs before parsing: "exit"/"quit"/"q" to leave,
    "mic" for a single voice command, "always-on" for the wake-word loop,
    "focus <chip>" to enter a chip-scoped mode, and conversational filler.
    Ctrl+C / EOF at the prompt exit cleanly. Every command's (input, intent,
    result) is written to vector memory via memory_save and to a rolling
    5-entry session_history used for reference resolution.
    """
    global _focused_chip
    print_banner()
    session_history = []

    while True:
        try:
            user_input = input(_get_prompt()).strip()
        except (EOFError, KeyboardInterrupt):
            print(colored("\n\n  nOS shutting down.\n", "dark_grey"))
            sys.exit(0)

        if not user_input:
            continue

        # Global exit
        if user_input.lower() in ("exit", "quit", "q") and _focused_chip is None:
            print(colored("\n  nOS shutting down.\n", "dark_grey"))
            break

        # Focus exit
        if _focused_chip is not None and user_input.lower() in _FOCUS_EXIT_WORDS:
            chip_name = _focused_chip.NAME
            _focused_chip = None
            print(colored(f"\n  Returned to nOS from {chip_name} mode.\n", "dark_grey"))
            continue

        # Focus mode — route to chip
        if _focused_chip is not None:
            _handle_focused(user_input, session_history)
            continue

        if user_input.lower() == "mic":
            user_input = listen()
            if not user_input:
                continue

        if user_input.lower() == "always-on":
            run_always_on(session_history)
            continue

        # Enter focus mode
        if _try_enter_focus(user_input):
            continue

        # Conversational short-circuit
        if re.match(r"^(?:hello|hi|hey|thanks|thank you|ok|okay|cool|great|good|nice|yes|no|sure)[\s!.]*$", user_input, re.I):
            print(colored("\n  hey. give me a command.\n", "dark_grey"))
            continue

        # Parse intent
        print(colored("  thinking...", "dark_grey") + "               ", end="\r")
        t0 = time.time()
        context = memory_recall(user_input)
        intents = parse_intent(user_input, context, session_history)

        # Execute
        result = route(intents)
        elapsed = time.time() - t0
        _update_session(session_history, user_input, intents, result)
        memory_save(user_input, intents if isinstance(intents, dict) else intents[0], result)

        print_result(intents if isinstance(intents, dict) else intents[0], result, elapsed)


if __name__ == "__main__":
    run()
