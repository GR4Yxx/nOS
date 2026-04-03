"""
Grid — dynamic action router.
Loads chips from nos.rig on startup. Routes intents to the correct chip.
"""
import importlib
import tomllib
from pathlib import Path

_RIG_PATH = Path(__file__).parent.parent / "nos.rig"

ROUTES: dict = {}

MEDIA_SUBACTIONS  = {"play", "pause", "next", "previous", "search", "volume"}
SYSTEM_SUBACTIONS = {"set", "get", "connect", "status", "list"}


def load(rig_path: Path = _RIG_PATH) -> None:
    """Read nos.rig, import enabled chips, build ROUTES."""
    global ROUTES
    ROUTES = {}

    with open(rig_path, "rb") as f:
        rig = tomllib.load(f)

    chips_conf = rig.get("chips", {})
    enabled    = chips_conf.get("enabled", [])

    for chip_name in enabled:
        chip = importlib.import_module(f"chips.{chip_name}")
        for action in chip.ACTIONS:
            ROUTES[action] = chip.handle


def route(intent) -> str:
    if isinstance(intent, list):
        results = []
        for i, step in enumerate(intent, 1):
            results.append(f"Step {i}: {_route_one(step)}")
        return "\n".join(results)
    return _route_one(intent)


def _route_one(intent: dict) -> str:
    action = intent.get("action", "unknown")

    # Normalize ambiguous sub-actions back to their parent chip
    if action in MEDIA_SUBACTIONS and intent.get("service"):
        intent = {**intent, "action": "media_control", "cmd": action}
        action = "media_control"
    elif action in SYSTEM_SUBACTIONS and intent.get("setting"):
        intent = {**intent, "action": "system_settings", "cmd": action}
        action = "system_settings"

    if action == "unknown":
        reason = intent.get("reason", "Unknown command.")
        return f"I don't know how to do that yet. ({reason})"

    handler = ROUTES.get(action)
    if not handler:
        return f"No chip loaded for action '{action}'."

    try:
        return handler(intent)
    except Exception as e:
        return f"Error executing '{action}': {e}"
