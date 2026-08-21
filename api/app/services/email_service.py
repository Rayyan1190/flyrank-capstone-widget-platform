import smtplib
from email.message import EmailMessage

from app.config import settings


def send_confirmation(to_email: str, widget_title: str) -> None:
    message = EmailMessage()
    message["Subject"] = f"Thanks for reaching out to {widget_title}"
    message["From"] = "no-reply@widget-platform.local"
    message["To"] = to_email
    message.set_content(
        f"Your submission to {widget_title} was received. "
        "This is an automated confirmation, no action is needed."
    )

    # A short timeout, Mailpit is a local container on the same
    # network, a real timeout here means something is genuinely wrong.
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=3) as smtp:
        smtp.send_message(message)