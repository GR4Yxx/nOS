import subprocess
import shutil
from termcolor import colored

NAME    = "install"
FOCUSABLE    = False
CAPABILITIES = ["install_app"]
EXAMPLES = [
    '"install discord" → {"action": "install_app", "target": "discord", "action_type": "install"}',
    '"get discord" → {"action": "install_app", "target": "discord", "action_type": "install"}',
    '"remove vlc" → {"action": "install_app", "target": "vlc", "action_type": "uninstall"}',
    '"uninstall vlc" → {"action": "install_app", "target": "vlc", "action_type": "uninstall"}',
    '"delete firefox" → {"action": "install_app", "target": "firefox", "action_type": "uninstall"}',
    '"get rid of spotify" → {"action": "install_app", "target": "spotify", "action_type": "uninstall"}',
]

PACKAGE_ALIASES = {
    # Browsers
    "firefox":              ("firefox",                 "pacman"),
    "chrome":               ("google-chrome",            "aur"),
    "chromium":             ("chromium",                "pacman"),
    # Communication
    "discord":              ("discord",                 "pacman"),
    "slack":                ("slack-desktop",            "aur"),
    "telegram":             ("telegram-desktop",         "pacman"),
    "zoom":                 ("zoom",                     "aur"),
    # Media
    "spotify":              ("spotify",                 "aur"),
    "vlc":                  ("vlc",                     "pacman"),
    "mpv":                  ("mpv",                     "pacman"),
    "audacity":             ("audacity",                "pacman"),
    # Dev tools
    "vscode":               ("visual-studio-code-bin",   "aur"),
    "code":                 ("visual-studio-code-bin",   "aur"),
    "visual studio code":   ("visual-studio-code-bin",   "aur"),
    "neovim":               ("neovim",                  "pacman"),
    "nvim":                 ("neovim",                  "pacman"),
    "vim":                  ("vim",                     "pacman"),
    "git":                  ("git",                     "pacman"),
    "docker":               ("docker",                  "pacman"),
    "nodejs":               ("nodejs",                  "pacman"),
    "node":                 ("nodejs",                  "pacman"),
    "python":               ("python",                  "pacman"),
    # System / utilities
    "htop":                 ("htop",                    "pacman"),
    "btop":                 ("btop",                    "pacman"),
    "curl":                 ("curl",                    "pacman"),
    "wget":                 ("wget",                    "pacman"),
    "unzip":                ("unzip",                   "pacman"),
    "tree":                 ("tree",                    "pacman"),
    "fzf":                  ("fzf",                     "pacman"),
    "fd":                   ("fd",                      "pacman"),
    "ripgrep":              ("ripgrep",                 "pacman"),
    "rg":                   ("ripgrep",                 "pacman"),
    # GUI / creative
    "steam":                ("steam",                   "pacman"),
    "gimp":                 ("gimp",                    "pacman"),
    "inkscape":             ("inkscape",                "pacman"),
    "blender":              ("blender",                 "pacman"),
    "obs":                  ("obs-studio",              "pacman"),
    "kdenlive":             ("kdenlive",                "pacman"),
    # Office / productivity
    "libreoffice":          ("libreoffice-fresh",       "pacman"),
    "thunderbird":          ("thunderbird",             "pacman"),
    "obsidian":             ("obsidian",                 "aur"),
    "notion":               ("notion-app-electron",      "aur"),
    # File managers
    "files":                ("nautilus",                "pacman"),
    "nautilus":             ("nautilus",                "pacman"),
    "thunar":               ("thunar",                  "pacman"),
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
    pkg, preferred = _resolve_package(target)

    if preferred == "aur":
        if not shutil.which("yay"):
            return f"'{pkg}' is an AUR package. Install yay first: https://aur.archlinux.org/packages/yay"
        print(colored(f"  installing '{pkg}' via yay (AUR)...", "dark_grey"))
        result = subprocess.run(["yay", "-S", "--noconfirm", pkg], text=True)
        return f"Installed '{pkg}'." if result.returncode == 0 else f"Install failed for '{pkg}' (exit {result.returncode})."

    print(colored(f"  installing '{pkg}' via pacman...", "dark_grey"))
    result = subprocess.run(
        ["sudo", "pacman", "-S", "--noconfirm", pkg],
        capture_output=True, text=True,
    )
    if result.returncode == 0:
        return f"Installed '{pkg}'."

    if "target not found" in result.stderr and shutil.which("yay"):
        print(colored(f"  not in official repos, trying AUR...", "dark_grey"))
        result = subprocess.run(["yay", "-S", "--noconfirm", pkg], text=True)
        return f"Installed '{pkg}' (AUR)." if result.returncode == 0 else f"Install failed for '{pkg}' (exit {result.returncode})."

    if shutil.which("flatpak"):
        print(colored(f"  trying flatpak...", "dark_grey"))
        result = subprocess.run(["flatpak", "install", "-y", pkg], text=True)
        return f"Installed '{pkg}' (flatpak)." if result.returncode == 0 else f"Install failed for '{pkg}'."

    return f"Could not install '{pkg}': {result.stderr.strip()}"


def _uninstall(target: str) -> str:
    pkg, _ = _resolve_package(target)
    result = subprocess.run(
        ["sudo", "pacman", "-R", "--noconfirm", pkg],
        capture_output=True, text=True,
    )
    return f"Removed '{pkg}'." if result.returncode == 0 else f"Could not remove '{pkg}': {result.stderr.strip()}"


def _resolve_package(name: str) -> tuple[str, str]:
    alias = PACKAGE_ALIASES.get(name)
    if alias:
        return alias
    return (name, "pacman")
