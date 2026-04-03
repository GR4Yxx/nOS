import os
import subprocess
import shutil
from . import wayland

NAME    = "app"
FOCUSABLE    = False
CAPABILITIES = ["open_app", "close_app"]
EXAMPLES = [
    '"open firefox" → {"action": "open_app", "target": "firefox"}',
    '"close spotify" → {"action": "close_app", "target": "spotify"}',
    '"launch discord" → {"action": "open_app", "target": "discord"}',
    '"kill firefox" → {"action": "close_app", "target": "firefox"}',
]

BINARY_ALIASES = {
    "firefox":            "firefox",
    "chrome":             "google-chrome-stable",
    "chromium":           "chromium",
    "discord":            "discord",
    "spotify":            "spotify",
    "vscode":             "code",
    "vs code":            "code",
    "visual studio code": "code",
    "steam":              "steam",
    "vlc":                "vlc",
    "gimp":               "gimp",
    "obs":                "obs",
    "terminal":           "foot",
    "files":              "nautilus",
}

GUI_APPS = {
    "firefox", "google-chrome-stable", "chromium", "discord", "spotify",
    "code", "steam", "vlc", "gimp", "obs", "foot", "nautilus",
}


def handle(intent: dict) -> str:
    action = intent.get("action")
    if action == "open_app":
        return _open(intent)
    elif action == "close_app":
        return _close(intent)
    return f"Unknown app action: '{action}'"


def _resolve_binary(name: str) -> str:
    return BINARY_ALIASES.get(name.lower().strip(), name.lower().strip())


def _is_running(binary: str) -> bool:
    return subprocess.run(["pgrep", "-x", binary], capture_output=True).returncode == 0


def _open(intent: dict) -> str:
    target = intent.get("target", "").strip()
    if not target:
        return "No app specified."

    binary = _resolve_binary(target)

    if not shutil.which(binary):
        return f"'{target}' not found. Try: install {target}"

    if _is_running(binary):
        return f"{target} is already running."

    if binary in GUI_APPS:
        return wayland.launch(binary)

    try:
        subprocess.Popen(
            [binary],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        return f"Opened {target}."
    except Exception as e:
        return f"Could not open '{target}': {e}"


def _close(intent: dict) -> str:
    target = intent.get("target", "").strip().lower()
    if not target:
        return "No app specified."
    result = subprocess.run(["pkill", "-f", target], capture_output=True, text=True)
    return f"Closed {target}." if result.returncode == 0 else f"No running process found for '{target}'."
