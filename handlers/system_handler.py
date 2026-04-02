import subprocess
import shutil


def handle(intent: dict) -> str:
    setting = intent.get("setting", "")
    action = intent.get("cmd") or intent.get("action", "set")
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

    if value is None:
        return "No volume value specified."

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

    pct = max(0, min(100, int(value)))
    rc, _, err = _run("brightnessctl", "set", f"{pct}%")
    return f"Brightness set to {pct}%." if rc == 0 else f"Could not set brightness: {err}"


def _wifi(action: str, network: str = None) -> str:
    if not shutil.which("nmcli"):
        return "nmcli not found. Install with: sudo pacman -S networkmanager"

    if action in ("get", "status"):
        rc, out, _ = _run("nmcli", "-t", "-f", "DEVICE,STATE,CONNECTION", "device", "status")
        if rc == 0:
            lines = [l for l in out.split("\n") if "wifi" in l.lower()]
            if lines:
                parts = lines[0].split(":")
                if len(parts) >= 3:
                    return f"WiFi: {parts[2]} ({parts[1]})"
        return "WiFi status unknown."

    if action == "connect":
        if not network:
            return "No network name specified."
        rc, _, err = _run("nmcli", "device", "wifi", "connect", network)
        return f"Connected to {network}." if rc == 0 else f"Could not connect to '{network}': {err}"

    return f"Unknown wifi action: '{action}'"
