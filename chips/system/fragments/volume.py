import shutil
import subprocess


def _run(*cmd) -> tuple[int, str, str]:
    result = subprocess.run(list(cmd), capture_output=True, text=True)
    return result.returncode, result.stdout.strip(), result.stderr.strip()


def handle(action: str, value) -> str:
    if action == "get":
        for tool, args in [
            ("wpctl",  ["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"]),
            ("pactl",  ["pactl", "get-sink-volume", "@DEFAULT_SINK@"]),
            ("amixer", ["amixer", "get", "Master"]),
        ]:
            if shutil.which(tool):
                rc, out, _ = _run(*args)
                return f"Volume: {out}" if rc == 0 else f"Could not get volume ({tool})."
        return "No audio tool found. Install pipewire or alsa-utils."

    if action == "mute":
        for tool, args in [
            ("wpctl",  ["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"]),
            ("pactl",  ["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"]),
            ("amixer", ["amixer", "set", "Master", "toggle"]),
        ]:
            if shutil.which(tool):
                rc, _, err = _run(*args)
                return "Mute toggled." if rc == 0 else f"Could not toggle mute: {err}"
        return "No audio tool found."

    if value is None:
        return "No volume value specified."

    if isinstance(value, str) and (value.startswith("+") or value.startswith("-")):
        delta = int(value)
        if shutil.which("wpctl"):
            op = "+" if delta > 0 else "-"
            rc, _, err = _run("wpctl", "set-volume", "-l", "1.0", "@DEFAULT_AUDIO_SINK@", f"{abs(delta)}%{op}")
            return f"Volume {'up' if delta > 0 else 'down'} {abs(delta)}%." if rc == 0 else f"Could not adjust volume: {err}"
        if shutil.which("pactl"):
            sign = f"+{delta}%" if delta > 0 else f"{delta}%"
            rc, _, err = _run("pactl", "set-sink-volume", "@DEFAULT_SINK@", sign)
            return f"Volume {'up' if delta > 0 else 'down'} {abs(delta)}%." if rc == 0 else f"Could not adjust volume: {err}"
        if shutil.which("amixer"):
            op = f"+{abs(delta)}%" if delta > 0 else f"-{abs(delta)}%"
            rc, _, err = _run("amixer", "set", "Master", op)
            return f"Volume {'up' if delta > 0 else 'down'} {abs(delta)}%." if rc == 0 else f"Could not adjust volume: {err}"
        return "No audio tool found."

    pct = max(0, min(100, int(value)))
    for tool, args in [
        ("wpctl",  ["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{pct}%"]),
        ("pactl",  ["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{pct}%"]),
        ("amixer", ["amixer", "set", "Master", f"{pct}%"]),
    ]:
        if shutil.which(tool):
            rc, _, err = _run(*args)
            return f"Volume set to {pct}%." if rc == 0 else f"Could not set volume: {err}"

    return "No audio tool found. Install pipewire (wpctl) or alsa-utils (amixer)."
