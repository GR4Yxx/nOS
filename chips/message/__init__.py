from .gels import discord, email as email_gel

NAME    = "message"
ACTIONS = ["send_message"]
EXAMPLES = discord.EXAMPLES + email_gel.EXAMPLES

_GELS = {
    "discord": discord,
    "email":   email_gel,
}


def handle(intent: dict) -> str:
    service = intent.get("service", "").strip().lower()
    if not intent.get("message", "").strip():
        return "No message content provided."
    gel = _GELS.get(service)
    if not gel:
        return f"Messaging service '{service}' not supported."
    return gel.handle(intent)
