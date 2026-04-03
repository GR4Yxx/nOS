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

BANNER = r"""
  ███╗   ██╗ ██████╗ ███████╗
  ████╗  ██║██╔═══██╗██╔════╝
  ██╔██╗ ██║██║   ██║███████╗
  ██║╚██╗██║██║   ██║╚════██║
  ██║ ╚████║╚██████╔╝███████║
  ╚═╝  ╚═══╝ ╚═════╝ ╚══════╝
"""

ACTION_COLORS = {
    "open_app":       "cyan",
    "close_app":      "cyan",
    "system_settings": "yellow",
    "file_search":    "blue",
    "file_create":    "blue",
    "file_delete":    "red",
    "file_move":      "blue",
    "web_search":     "magenta",
    "install_app":    "green",
    "get_data":       "cyan",
    "send_message":   "yellow",
    "media_control":  "magenta",
    "unknown":        "red",
}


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


def run():
    print_banner()
    session_history = []

    while True:
        try:
            user_input = input(colored("nOS › ", "cyan", attrs=["bold"])).strip()
        except (EOFError, KeyboardInterrupt):
            print(colored("\n\n  nOS shutting down.\n", "dark_grey"))
            sys.exit(0)

        if not user_input:
            continue

        if user_input.lower() in ("exit", "quit", "q"):
            print(colored("\n  nOS shutting down.\n", "dark_grey"))
            break

        if user_input.lower() == "mic":
            user_input = listen()
            if not user_input:
                continue

        if user_input.lower() == "always-on":
            run_always_on(session_history)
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
