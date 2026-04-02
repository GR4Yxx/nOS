"""
Messaging handler — Discord bot API + email via SMTP.
Requires credentials in config.py.
"""
import smtplib
from email.mime.text import MIMEText


def handle(intent: dict) -> str:
    service = intent.get("service", "").strip().lower()
    message = intent.get("message", "").strip()

    if not message:
        return "No message content provided."

    if service == "discord":
        return _send_discord(intent)
    elif service == "email":
        return _send_email(intent)
    else:
        return f"Messaging service '{service}' not supported."


def _send_discord(intent: dict) -> str:
    channel = intent.get("channel", "general").strip()
    message = intent.get("message", "").strip()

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
        if resp.status_code == 200:
            return f"Sent to #{channel}: \"{message}\""
        else:
            return f"Discord API error {resp.status_code}: {resp.text}"
    except Exception as e:
        return f"Could not send Discord message: {e}"


def _send_email(intent: dict) -> str:
    to = intent.get("to", "").strip()
    subject = intent.get("subject", "(no subject)").strip()
    message = intent.get("message", "").strip()

    if not to:
        return "No recipient specified."

    try:
        from config import EMAIL_ADDRESS, EMAIL_PASSWORD, SMTP_SERVER, SMTP_PORT
    except ImportError:
        return "Email not configured. Add EMAIL_ADDRESS, EMAIL_PASSWORD, SMTP_SERVER, SMTP_PORT to config.py."

    try:
        msg = MIMEText(message)
        msg["Subject"] = subject
        msg["From"] = EMAIL_ADDRESS
        msg["To"] = to

        with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT) as server:
            server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            server.sendmail(EMAIL_ADDRESS, [to], msg.as_string())

        return f"Email sent to {to}."
    except Exception as e:
        return f"Could not send email: {e}"
