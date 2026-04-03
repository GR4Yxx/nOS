import shutil
import subprocess
from pathlib import Path

NAME    = "file"
FOCUSABLE    = False
CAPABILITIES = ["file_search", "file_create", "file_delete", "file_move", "file_rename"]
EXAMPLES = [
    '"find my resume" → {"action": "file_search", "query": "resume"}',
    '"create a file called notes.txt" → {"action": "file_create", "name": "notes.txt", "type": "file"}',
    '"create a folder called projects" → {"action": "file_create", "name": "projects", "type": "dir"}',
    '"delete ~/notes.txt" → {"action": "file_delete", "path": "~/notes.txt"}',
    '"move notes.txt to documents" → {"action": "file_move", "src": "~/notes.txt", "dest": "~/Documents/notes.txt"}',
    '"rename notes.txt to journal.txt" → {"action": "file_rename", "src": "~/notes.txt", "new_name": "journal.txt"}',
]


def handle(intent: dict) -> str:
    action = intent.get("action")
    if action == "file_search":
        return _search(intent)
    elif action == "file_create":
        return _create(intent)
    elif action == "file_delete":
        return _delete(intent)
    elif action == "file_move":
        return _move(intent)
    elif action == "file_rename":
        return _rename(intent)
    return f"Unknown file action: '{action}'"


def _search(intent: dict) -> str:
    query = intent.get("query", "").strip()
    if not query:
        return "No search query provided."

    home = Path.home()
    matches = []
    if shutil.which("fd"):
        fd_result = subprocess.run(
            ["fd", "--type", "f", "--hidden", "--exclude", ".git",
             "--exclude", "venv", "-i", query, str(home)],
            capture_output=True, text=True, timeout=15,
        )
        if fd_result.returncode == 0 and fd_result.stdout.strip():
            matches = fd_result.stdout.strip().split("\n")[:10]

    if not matches:
        find_result = subprocess.run(
            ["find", str(home), "-iname", f"*{query}*",
             "-not", "-path", "*/.*", "-not", "-path", "*/venv/*"],
            capture_output=True, text=True, timeout=15,
        )
        matches = find_result.stdout.strip().split("\n")[:10] if find_result.stdout.strip() else []

    if not matches or matches == [""]:
        return f"No files found matching '{query}'."

    result = f"Found {len(matches)} result(s) for '{query}':\n"
    for m in matches:
        result += f"  {m}\n"
    return result.strip()


def _create(intent: dict) -> str:
    name = intent.get("name", "").strip()
    path = intent.get("path", "~").strip()
    ftype = intent.get("type", "file").strip()

    if not name:
        return "No filename specified."

    target = Path(path).expanduser() / name
    try:
        if ftype == "dir":
            target.mkdir(parents=True, exist_ok=True)
            return f"Created directory: {target}"
        else:
            target.touch(exist_ok=True)
            return f"Created file: {target}"
    except Exception as e:
        return f"Could not create '{target}': {e}"


def _delete(intent: dict) -> str:
    path = intent.get("path", "").strip()
    if not path:
        return "No path specified."

    target = Path(path).expanduser()
    if not target.exists():
        return f"'{target}' does not exist."

    home = Path.home()
    if target == home or str(target) == "/":
        return "Refusing to delete home directory or root."

    confirm = input(f"  Confirm delete '{target}'? [y/N] ").strip().lower()
    if confirm != "y":
        return "Delete cancelled."

    try:
        if target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()
        return f"Deleted: {target}"
    except Exception as e:
        return f"Could not delete '{target}': {e}"


def _find_dir(name: str) -> Path | None:
    clean = name.rstrip("/")
    home = Path.home()
    if shutil.which("fd"):
        result = subprocess.run(
            ["fd", "--type", "d", "-i", clean, str(home),
             "--exclude", ".git", "--exclude", "venv"],
            capture_output=True, text=True, timeout=10,
        )
        if result.returncode == 0 and result.stdout.strip():
            return Path(result.stdout.strip().split("\n")[0])
    result = subprocess.run(
        ["find", str(home), "-type", "d", "-iname", clean,
         "-not", "-path", "*/.*", "-not", "-path", "*/venv/*"],
        capture_output=True, text=True, timeout=10,
    )
    if result.stdout.strip():
        return Path(result.stdout.strip().split("\n")[0])
    return None


def _rename(intent: dict) -> str:
    src = intent.get("src", "").strip()
    new_name = intent.get("new_name", "").strip()
    if not src or not new_name:
        return "Source path and new name required."

    src_path = Path(src).expanduser()
    if not src_path.exists():
        return f"'{src_path}' does not exist."

    dest_path = src_path.parent / new_name
    if dest_path.exists():
        return f"'{new_name}' already exists in {src_path.parent}."

    try:
        src_path.rename(dest_path)
        return f"Renamed '{src_path.name}' → '{new_name}'"
    except Exception as e:
        return f"Could not rename: {e}"


def _move(intent: dict) -> str:
    src = intent.get("src", "").strip()
    dest = intent.get("dest", "").strip()
    if not src or not dest:
        return "Source and destination paths required."

    src_path = Path(src).expanduser()
    dest_path = Path(dest).expanduser()

    if not src_path.exists():
        return f"Source '{src_path}' does not exist."

    if not dest_path.exists():
        found = _find_dir(dest_path.name if dest_path.name else dest)
        if found:
            dest_path = found / src_path.name
        else:
            return f"Destination '{dest}' not found. Create the folder first."

    try:
        shutil.move(str(src_path), str(dest_path))
        return f"Moved '{src_path}' → '{dest_path}'"
    except Exception as e:
        return f"Could not move file: {e}"
