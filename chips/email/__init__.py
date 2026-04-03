import imaplib
import email as email_lib
import smtplib
from email.header import decode_header
from email.mime.text import MIMEText

NAME         = "email"
FOCUSABLE    = False
CAPABILITIES = ["email_send", "email_read"]
EXAMPLES = [
    '"what emails do I have" → {"action": "email_read"}',
    '"check my inbox" → {"action": "email_read"}',
    '"find emails about invoice" → {"action": "email_read", "query": "invoice"}',
    '"email john@example.com saying the report is ready" → {"action": "email_send", "to": "john@example.com", "subject": "report", "message": "the report is ready"}',
    '"send an email to mom subject dinner message are you free saturday" → {"action": "email_send", "to": "mom", "subject": "dinner", "message": "are you free saturday"}',
]


def handle(intent: dict) -> str:
    action = intent.get("action", "")
    if action == "email_send":
        return _send(intent)
    elif action == "email_read":
        return _read(intent)
    return f"Unknown email action: '{action}'"


def _send(intent: dict) -> str:
    to      = intent.get("to", "").strip()
    subject = intent.get("subject", "(no subject)").strip()
    message = intent.get("message", "").strip()

    if not to:
        return "No recipient specified."
    if not message:
        return "No message content provided."

    try:
        from config import EMAIL_ADDRESS, EMAIL_PASSWORD, SMTP_SERVER, SMTP_PORT
    except ImportError:
        return "Email not configured. Add EMAIL_ADDRESS, EMAIL_PASSWORD, SMTP_SERVER, SMTP_PORT to config.py."

    try:
        msg            = MIMEText(message)
        msg["Subject"] = subject
        msg["From"]    = EMAIL_ADDRESS
        msg["To"]      = to
        with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT) as server:
            server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            server.sendmail(EMAIL_ADDRESS, [to], msg.as_string())
        return f"Email sent to {to}."
    except Exception as e:
        return f"Could not send email: {e}"


def _read(intent: dict) -> str:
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
