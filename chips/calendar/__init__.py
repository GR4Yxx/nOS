NAME         = "calendar"
FOCUSABLE    = False
CAPABILITIES = ["calendar_read"]
EXAMPLES = [
    '"what\'s on my calendar" → {"action": "calendar_read"}',
    '"show my schedule" → {"action": "calendar_read"}',
    '"what do I have today" → {"action": "calendar_read"}',
]


def handle(intent: dict) -> str:
    return "Calendar integration not yet implemented."
