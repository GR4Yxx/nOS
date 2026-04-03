import imaplib
import email as email_lib
from email.header import decode_header

NAME     = "email"
CHIP     = "data"
ACTIONS  = []
EXAMPLES = [
    '"what emails do I have" → {"action": "get_data", "source": "email"}',
    '"check my inbox" → {"action": "get_data", "source": "email"}',
    '"find emails about invoice" → {"action": "get_data", "source": "email", "query": "invoice"}',
]


def handle(intent: dict) -> str:
    query = intent.get("query", "").strip()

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
        ids = data[0].split()[-10:]

        emails = []
        for eid in reversed(ids):
            _, msg_data = mail.fetch(eid, "(RFC822)")
            msg     = email_lib.message_from_bytes(msg_data[0][1])
            subject = _decode(msg.get("Subject", "(no subject)"))
            sender  = _decode(msg.get("From", "unknown"))
            date    = msg.get("Date", "")[:16]
            emails.append((sender[:30], subject[:50], date[:16]))

        mail.logout()

        if not emails:
            return "No emails found."

        lines = [f"{'FROM':<32} {'SUBJECT':<52} {'DATE':<16}", "─" * 100]
        for sender, subject, date in emails:
            lines.append(f"{sender:<32} {subject:<52} {date:<16}")
        return "\n".join(lines)

    except Exception as e:
        return f"Could not fetch emails: {e}"


def _decode(value: str) -> str:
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
