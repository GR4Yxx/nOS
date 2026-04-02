import subprocess
import shutil


def handle(intent: dict) -> str:
    setting = intent.get("setting", "")
    action = intent.get("action_type") or intent.get("cmd") or "set"
    value = intent.get("value")
    network = intent.get("network")

    if setting == "volume":
        return _volume(action, value)
    elif setting == "brightness":
        return _brightness(action, value)
    elif setting == "wifi":
        return _wifi(action, network)
    else:
        return f"Unknown setting: '{setting}'"


def _run(*cmd) -> tuple[int, str, str]:
    result = subprocess.run(list(cmd), capture_output=True, text=True)
    return result.returncode, result.stdout.strip(), result.stderr.strip()


def _volume(action: str, value) -> str:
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

    # Relative adjustment: "+10" or "-10"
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


def _brightness(action: str, value) -> str:
    if not shutil.which("brightnessctl"):
        return "brightnessctl not found. Install with: sudo pacman -S brightnessctl"

    if action == "get":
        rc, out, _ = _run("brightnessctl", "get")
        return f"Brightness: {out}" if rc == 0 else "Could not get brightness."

    if value is None:
        return "No brightness value specified."

    # Relative adjustment: "+10" or "-10"
    if isinstance(value, str) and (value.startswith("+") or value.startswith("-")):
        delta = int(value)
        op = f"{abs(delta)}%+" if delta > 0 else f"{abs(delta)}%-"
        rc, _, err = _run("brightnessctl", "set", op)
        return f"Brightness {'up' if delta > 0 else 'down'} {abs(delta)}%." if rc == 0 else f"Could not adjust brightness: {err}"

    pct = max(0, min(100, int(value)))
    rc, _, err = _run("brightnessctl", "set", f"{pct}%")
    return f"Brightness set to {pct}%." if rc == 0 else f"Could not set brightness: {err}"


def _wifi(action: str, network: str = None) -> str:
    if not shutil.which("nmcli"):
        return "nmcli not found. Install with: sudo pacman -S networkmanager"

    if action in ("get", "status"):
        rc, out, _ = _run("nmcli", "-t", "-f", "TYPE,DEVICE,STATE,CONNECTION", "device", "status")
        if rc == 0:
            for line in out.split("\n"):
                parts = line.split(":")
                if len(parts) >= 4 and parts[0] == "wifi":
                    state, connection = parts[2], parts[3]
                    if connection:
                        return f"WiFi: {connection} ({state})"
                    return f"WiFi: {state}"
        return "WiFi status unknown."

    if action == "connect":
        if not network:
            return "No network name specified."
        rc, _, err = _run("nmcli", "device", "wifi", "connect", network)
        return f"Connected to {network}." if rc == 0 else f"Could not connect to '{network}': {err}"

    return f"Unknown wifi action: '{action}'"
