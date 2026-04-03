import subprocess


def launch(binary: str) -> str:
    """Launch binary into the running Sway session via swaymsg."""
    try:
        result = subprocess.run(
            ["swaymsg", "exec", binary],
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        return "swaymsg not found — is Sway running?"
    except Exception as e:
        return f"Failed to launch '{binary}': {e}"

    if result.returncode != 0:
        return f"swaymsg failed: {result.stderr.strip() or 'unknown error'}"

    return f"Opened {binary}."
