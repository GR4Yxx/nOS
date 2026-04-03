import subprocess
from pathlib import Path
from .gels import email as email_gel, calendar as calendar_gel

NAME    = "data"
ACTIONS = ["get_data"]
EXAMPLES = email_gel.EXAMPLES + calendar_gel.EXAMPLES + [
    '"show recent files" → {"action": "get_data", "source": "files"}',
]

_GELS = {
    "email":    email_gel,
    "calendar": calendar_gel,
}


def handle(intent: dict) -> str:
    source = intent.get("source", "").strip().lower()

    if source in _GELS:
        return _GELS[source].handle(intent)
    elif source == "files":
        return _recent_files(intent.get("query", "").strip())
    else:
        return f"Data source '{source}' not supported yet."


def _recent_files(query: str = "") -> str:
    home = Path.home()
    cmd  = ["find", str(home), "-type", "f",
            "-not", "-path", "*/.*",
            "-not", "-path", "*/venv/*",
            "-newer", str(home / ".bashrc")]
    if query:
        cmd += ["-iname", f"*{query}*"]

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
    files  = result.stdout.strip().split("\n")[:10] if result.stdout.strip() else []

    if not files or files == [""]:
        return "No recent files found."

    return "Recent files:\n" + "\n".join(f"  {f}" for f in files)
