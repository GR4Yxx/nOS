"""
Inline data display handler.
Email requires IMAP credentials in config.py.
"""
import imaplib
import email
from email.header import decode_header
from pathlib import Path
import os


def handle(intent: dict) -> str:
    source = intent.get("source", "").strip().lower()
    query = intent.get("query", "").strip()

    if source == "email":
        return _get_emails(query)
    elif source == "files":
        return _get_recent_files(query)
    else:
        return f"Data source '{source}' not supported yet."


def _get_emails(query: str = "") -> str:
    try:
        from config import EMAIL_ADDRESS, EMAIL_PASSWORD, IMAP_SERVER
    except ImportError:
        return "Email not configured. Add EMAIL_ADDRESS, EMAIL_PASSWORD, IMAP_SERVER to config.py."

    try:
        mail = imaplib.IMAP4_SSL(IMAP_SERVER)
        mail.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        mail.select("inbox")

        search_term = f'(SUBJECT "{query}")' if query else "ALL"
        _, data = mail.search(None, search_term)
        ids = data[0].split()[-10:]  # last 10

        emails = []
        for eid in reversed(ids):
            _, msg_data = mail.fetch(eid, "(RFC822)")
            msg = email.message_from_bytes(msg_data[0][1])

            subject = _decode_header(msg.get("Subject", "(no subject)"))
            sender = _decode_header(msg.get("From", "unknown"))
            date = msg.get("Date", "")[:16]

            emails.append((sender[:30], subject[:50], date[:16]))

        mail.logout()

        if not emails:
            return "No emails found."

        lines = [f"{'FROM':<32} {'SUBJECT':<52} {'DATE':<16}"]
        lines.append("─" * 100)
        for sender, subject, date in emails:
            lines.append(f"{sender:<32} {subject:<52} {date:<16}")

        return "\n".join(lines)

    except Exception as e:
        return f"Could not fetch emails: {e}"


def _decode_header(value: str) -> str:
    try:
        parts = decode_header(value)
        decoded = []
        for part, enc in parts:
            if isinstance(part, bytes):
                decoded.append(part.decode(enc or "utf-8", errors="replace"))
            else:
                decoded.append(str(part))
        return " ".join(decoded)
    except Exception:
        return str(value)


def _get_recent_files(query: str = "") -> str:
    home = Path.home()
    import subprocess

    cmd = ["find", str(home), "-type", "f",
           "-not", "-path", "*/.*",
           "-not", "-path", "*/venv/*",
           "-newer", str(home / ".bashrc")]

    if query:
        cmd += ["-iname", f"*{query}*"]

    result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
    files = result.stdout.strip().split("\n")[:10] if result.stdout.strip() else []

    if not files or files == [""]:
        return "No recent files found."

    lines = ["Recent files:"]
    for f in files:
        lines.append(f"  {f}")
    return "\n".join(lines)
