NAME         = "discord"
FOCUSABLE    = False
CAPABILITIES = ["discord_send"]
EXAMPLES = [
    '"send a discord message in general saying hello" → {"action": "discord_send", "channel": "general", "message": "hello"}',
    '"tell general on discord: meeting at 5" → {"action": "discord_send", "channel": "general", "message": "meeting at 5"}',
    '"discord message to announcements: server is back up" → {"action": "discord_send", "channel": "announcements", "message": "server is back up"}',
]


def handle(intent: dict) -> str:
    channel = intent.get("channel", "general").strip()
    message = intent.get("message", "").strip()

    if not message:
        return "No message content provided."

    try:
        from config import DISCORD_BOT_TOKEN, DISCORD_CHANNEL_IDS
    except ImportError:
        return "Discord not configured. Add DISCORD_BOT_TOKEN and DISCORD_CHANNEL_IDS to config.py."

    import requests

    channel_id = DISCORD_CHANNEL_IDS.get(channel)
    if not channel_id:
        return f"Channel '{channel}' not found in config. Add it to DISCORD_CHANNEL_IDS."

    try:
        resp = requests.post(
            f"https://discord.com/api/v10/channels/{channel_id}/messages",
            headers={"Authorization": f"Bot {DISCORD_BOT_TOKEN}", "Content-Type": "application/json"},
            json={"content": message},
            timeout=10,
        )
        return f"Sent to #{channel}: \"{message}\"" if resp.status_code == 200 else f"Discord API error {resp.status_code}: {resp.text}"
    except Exception as e:
        return f"Could not send Discord message: {e}"
