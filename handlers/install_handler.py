import subprocess
import shutil

# Map common names to actual package names per manager
PACKAGE_ALIASES = {
    "spotify": {"aur": "spotify"},
    "discord": {"pacman": "discord"},
    "firefox": {"pacman": "firefox"},
    "chrome": {"aur": "google-chrome"},
    "chromium": {"pacman": "chromium"},
    "vlc": {"pacman": "vlc"},
    "code": {"aur": "visual-studio-code-bin"},
    "vscode": {"aur": "visual-studio-code-bin"},
    "steam": {"pacman": "steam"},
    "gimp": {"pacman": "gimp"},
    "obs": {"pacman": "obs-studio"},
}


def handle(intent: dict) -> str:
    target = intent.get("target", "").strip().lower()
    action_type = intent.get("action_type", "install")

    if not target:
        return "No app specified."

    if action_type == "uninstall":
        return _uninstall(target)
    return _install(target)


def _install(target: str) -> str:
    pkg = _resolve_package(target)
    manager = _detect_manager(pkg)

    print(f"  Installing '{pkg}' via {manager}...")

    if manager == "pacman":
        cmd = ["sudo", "pacman", "-S", "--noconfirm", pkg]
    elif manager == "yay":
        cmd = ["yay", "-S", "--noconfirm", pkg]
    elif manager == "flatpak":
        cmd = ["flatpak", "install", "-y", pkg]
    else:
        return f"No package manager available to install '{pkg}'."

    try:
        result = subprocess.run(cmd, capture_output=False, text=True)
        return f"Installed '{pkg}'." if result.returncode == 0 else f"Install failed for '{pkg}' (exit {result.returncode})."
    except Exception as e:
        return f"Install error: {e}"


def _uninstall(target: str) -> str:
    pkg = _resolve_package(target)
    result = subprocess.run(
        ["sudo", "pacman", "-R", "--noconfirm", pkg],
        capture_output=True, text=True,
    )
    return f"Removed '{pkg}'." if result.returncode == 0 else f"Could not remove '{pkg}': {result.stderr.strip()}"


def _resolve_package(name: str) -> str:
    alias = PACKAGE_ALIASES.get(name)
    if alias:
        # Return first value (prefer pacman > aur)
        return list(alias.values())[0]
    return name


def _detect_manager(pkg: str) -> str:
    # Check if it's an AUR package alias
    for app, managers in PACKAGE_ALIASES.items():
        if pkg in managers.values() and "aur" in managers:
            if shutil.which("yay"):
                return "yay"

    if shutil.which("pacman"):
        return "pacman"
    if shutil.which("yay"):
        return "yay"
    if shutil.which("flatpak"):
        return "flatpak"
    return "none"
