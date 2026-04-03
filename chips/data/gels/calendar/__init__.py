NAME     = "calendar"
CHIP     = "data"
ACTIONS  = []
EXAMPLES = [
    '"what\'s on my calendar" → {"action": "get_data", "source": "calendar"}',
    '"show my schedule" → {"action": "get_data", "source": "calendar"}',
]


def handle(intent: dict) -> str:
    return "Calendar integration not yet implemented."
