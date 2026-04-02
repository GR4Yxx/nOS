from handlers import (
    app_handler,
    system_handler,
    file_handler,
    web_handler,
    install_handler,
    data_handler,
    message_handler,
    media_handler,
)

ROUTES = {
    "open_app":       app_handler.open_app,
    "close_app":      app_handler.close_app,
    "system_settings": system_handler.handle,
    "file_search":    file_handler.search,
    "file_create":    file_handler.create,
    "file_delete":    file_handler.delete,
    "file_move":      file_handler.move,
    "file_rename":    file_handler.rename,
    "web_search":     web_handler.search,
    "install_app":    install_handler.handle,
    "get_data":       data_handler.handle,
    "send_message":   message_handler.handle,
    "media_control":  media_handler.handle,
}


MEDIA_SUBACTIONS = {"play", "pause", "next", "previous", "search", "volume"}
SYSTEM_SUBACTIONS = {"set", "get", "connect", "status"}


def route(intent) -> str:
    # Multi-action: execute each step sequentially and combine results
    if isinstance(intent, list):
        results = []
        for i, step in enumerate(intent, 1):
            results.append(f"Step {i}: {_route_one(step)}")
        return "\n".join(results)
    return _route_one(intent)


def _route_one(intent: dict) -> str:
    action = intent.get("action", "unknown")

    # Normalize ambiguous sub-actions back to their parent action
    # Preserve the sub-action in "cmd" so handlers can still use it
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
        return f"No handler for action '{action}' yet."

    try:
        return handler(intent)
    except Exception as e:
        return f"Error executing '{action}': {e}"

