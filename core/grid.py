"""
Grid — dynamic action router.
Loads chips from nos.rig on startup. Routes intents to the correct chip.
"""
import importlib
import tomllib
from pathlib import Path

_RIG_PATH = Path(__file__).parent.parent / "nos.rig"

ROUTES: dict = {}


def load(rig_path: Path = _RIG_PATH) -> None:
    """Read nos.rig, import enabled chips, build ROUTES from each chip's CAPABILITIES."""
    global ROUTES
    ROUTES = {}

    with open(rig_path, "rb") as f:
        rig = tomllib.load(f)

    enabled = rig.get("chips", {}).get("enabled", [])

    for chip_name in enabled:
        chip = importlib.import_module(f"chips.{chip_name}")
        for capability in chip.CAPABILITIES:
            ROUTES[capability] = chip.handle


def route(intent) -> str:
    if isinstance(intent, list):
        results = []
        for i, step in enumerate(intent, 1):
            results.append(f"Step {i}: {_route_one(step)}")
        return "\n".join(results)
    return _route_one(intent)


def _route_one(intent: dict) -> str:
    action = intent.get("action", "unknown")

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
