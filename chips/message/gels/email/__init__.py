import smtplib
from email.mime.text import MIMEText

NAME     = "email"
CHIP     = "message"
ACTIONS  = []
EXAMPLES = [
    '"email john@example.com saying the report is ready" → {"action": "send_message", "service": "email", "to": "john@example.com", "subject": "report", "message": "the report is ready"}',
    '"send an email to mom subject dinner message are you free saturday" → {"action": "send_message", "service": "email", "to": "mom", "subject": "dinner", "message": "are you free saturday"}',
]


def handle(intent: dict) -> str:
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
        msg             = MIMEText(message)
        msg["Subject"]  = subject
        msg["From"]     = EMAIL_ADDRESS
        msg["To"]       = to

        with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT) as server:
            server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            server.sendmail(EMAIL_ADDRESS, [to], msg.as_string())

        return f"Email sent to {to}."
    except Exception as e:
        return f"Could not send email: {e}"
