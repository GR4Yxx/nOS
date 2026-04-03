from .fragments import volume, brightness, wifi

NAME    = "system"
FOCUSABLE    = False
CAPABILITIES = ["system_settings"]
EXAMPLES = [
    '"set volume to 50" → {"action": "system_settings", "setting": "volume", "action_type": "set", "value": 50}',
    '"turn brightness down to 40" → {"action": "system_settings", "setting": "brightness", "action_type": "set", "value": 40}',
    '"mute" → {"action": "system_settings", "setting": "volume", "action_type": "mute"}',
    '"what wifi am I on" → {"action": "system_settings", "setting": "wifi", "action_type": "get"}',
    '"list wifi networks" → {"action": "system_settings", "setting": "wifi", "action_type": "list"}',
    '"scan for wifi" → {"action": "system_settings", "setting": "wifi", "action_type": "list"}',
    '"show available networks" → {"action": "system_settings", "setting": "wifi", "action_type": "list"}',
    '"what networks are nearby" → {"action": "system_settings", "setting": "wifi", "action_type": "list"}',
    '"connect to Bumblebee password abc123" → {"action": "system_settings", "setting": "wifi", "action_type": "connect", "network": "Bumblebee", "password": "abc123"}',
]


def handle(intent: dict) -> str:
    setting = intent.get("setting", "")
    action  = intent.get("action_type") or intent.get("cmd") or "set"
    value   = intent.get("value")
    network = intent.get("network")

    if setting == "volume":
        return volume.handle(action, value)
    elif setting == "brightness":
        return brightness.handle(action, value)
    elif setting == "wifi":
        return wifi.handle(action, network, intent)
    else:
        return f"Unknown setting: '{setting}'"
