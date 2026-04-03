import shutil
import subprocess


def _run(*cmd) -> tuple[int, str, str]:
    result = subprocess.run(list(cmd), capture_output=True, text=True)
    return result.returncode, result.stdout.strip(), result.stderr.strip()


def handle(action: str, value) -> str:
    if not shutil.which("brightnessctl"):
        return "brightnessctl not found. Install with: sudo pacman -S brightnessctl"

    if action == "get":
        rc, out, _ = _run("brightnessctl", "get")
        return f"Brightness: {out}" if rc == 0 else "Could not get brightness."

    if value is None:
        return "No brightness value specified."

    if isinstance(value, str) and (value.startswith("+") or value.startswith("-")):
        delta = int(value)
        op = f"{abs(delta)}%+" if delta > 0 else f"{abs(delta)}%-"
        rc, _, err = _run("brightnessctl", "set", op)
        return f"Brightness {'up' if delta > 0 else 'down'} {abs(delta)}%." if rc == 0 else f"Could not adjust brightness: {err}"

    pct = max(0, min(100, int(value)))
    rc, _, err = _run("brightnessctl", "set", f"{pct}%")
    return f"Brightness set to {pct}%." if rc == 0 else f"Could not set brightness: {err}"
