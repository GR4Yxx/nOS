import shutil
import subprocess


def _run(*cmd) -> tuple[int, str, str]:
    result = subprocess.run(list(cmd), capture_output=True, text=True)
    return result.returncode, result.stdout.strip(), result.stderr.strip()


def _resolve_ssid(name: str) -> str | None:
    rc, out, _ = _run("nmcli", "-t", "-f", "SSID", "device", "wifi", "list")
    if rc != 0:
        return None
    for ssid in out.strip().split("\n"):
        ssid = ssid.strip()
        if ssid.lower() == name.lower():
            return ssid
    return None


def handle(action: str, network: str = None, intent: dict = None) -> str:
    intent = intent or {}
    if not shutil.which("nmcli"):
        return "nmcli not found. Install with: sudo pacman -S networkmanager"

    if action == "list":
        rc, out, _ = _run("nmcli", "-f", "SSID,SIGNAL,SECURITY", "device", "wifi", "list")
        if rc == 0 and out.strip():
            return "Available networks:\n" + "\n".join(f"  {l}" for l in out.strip().split("\n"))
        return "No networks found (try: sudo nmcli device wifi rescan)."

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

        network = _resolve_ssid(network) or network
        password = intent.get("password", "").strip()

        if password:
            rc, _, err = _run("nmcli", "device", "wifi", "connect", network, "password", password)
            return f"Connected to {network}." if rc == 0 else f"Could not connect to '{network}': {err}"

        rc, _, err = _run("nmcli", "device", "wifi", "connect", network)
        if rc == 0:
            return f"Connected to {network}."

        if "Secrets were required" in err or "password" in err.lower():
            try:
                password = input(f"  Password for '{network}': ").strip()
            except (EOFError, KeyboardInterrupt):
                return "Connection cancelled."
            if not password:
                return "No password entered. Connection cancelled."
            rc, _, err = _run("nmcli", "device", "wifi", "connect", network, "password", password)
            return f"Connected to {network}." if rc == 0 else f"Could not connect to '{network}': {err}"

        return f"Could not connect to '{network}': {err}"

    return f"Unknown wifi action: '{action}'"
