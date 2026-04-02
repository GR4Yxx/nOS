import os
import subprocess
import shutil
from . import wayland_sandbox

# Maps common/spoken names to actual binary names
BINARY_ALIASES = {
    "firefox":        "firefox",
    "chrome":         "google-chrome-stable",
    "chromium":       "chromium",
    "discord":        "discord",
    "spotify":        "spotify",
    "vscode":         "code",
    "vs code":        "code",
    "visual studio code": "code",
    "steam":          "steam",
    "vlc":            "vlc",
    "gimp":           "gimp",
    "obs":            "obs",
    "terminal":       "foot",
    "files":          "nautilus",
}

# Apps that need a display (Wayland/X11) to run
GUI_APPS = {
    "firefox", "google-chrome-stable", "chromium", "discord", "spotify",
    "code", "steam", "vlc", "gimp", "obs", "foot", "nautilus",
}

def _has_display() -> bool:
    return bool(os.environ.get("WAYLAND_DISPLAY") or os.environ.get("DISPLAY"))


def _resolve_binary(name: str) -> str:
    name = name.lower().strip()
    return BINARY_ALIASES.get(name, name)


def _is_running(binary: str) -> bool:
    result = subprocess.run(["pgrep", "-x", binary], capture_output=True)
    return result.returncode == 0


def open_app(intent: dict) -> str:
    target = intent.get("target", "").strip()
    if not target:
        return "No app specified."

    binary = _resolve_binary(target)

    if not shutil.which(binary):
        return f"'{target}' not found. Try: install {target}"

    if _is_running(binary):
        return f"{target} is already running."

    if binary in GUI_APPS:
        return wayland_sandbox.launch(binary)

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


def close_app(intent: dict) -> str:
    target = intent.get("target", "").strip().lower()
    if not target:
        return "No app specified."
    result = subprocess.run(
        ["pkill", "-f", target],
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        return f"Closed {target}."
    else:
        return f"No running process found for '{target}'."
