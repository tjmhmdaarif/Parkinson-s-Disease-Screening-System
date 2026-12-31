"""Send the PDF report by Gmail SMTP using a Gmail address and an App Password.

Set these in the environment (Render -> Environment, or your shell). Never put them in code:
  GMAIL_USER          the Gmail address, e.g. yourname@gmail.com
  GMAIL_APP_PASSWORD  the 16-character App Password from Google (not your normal password)

Tries port 465 (SSL) first, then 587 (STARTTLS). Note: some cloud hosts block
outbound SMTP ports; see README for details.
"""
import os
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")


class MailError(Exception):
    pass


def config_from_env() -> dict | None:
    user = os.getenv("GMAIL_USER", "").strip()
    password = os.getenv("GMAIL_APP_PASSWORD", "").replace(" ", "").strip()
    return {"user": user, "password": password} if user and password else None


def build_message(sender: str, to: str, subject: str, text: str,
                  attachment: bytes | None = None, attachment_name: str = "report.pdf") -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = formataddr(("Parkinson's Screening", sender))
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(text)
    if attachment is not None:
        msg.add_attachment(attachment, maintype="application", subtype="pdf", filename=attachment_name)
    return msg


def _attempt(port: int, msg: EmailMessage, user: str, password: str, timeout: int = 15) -> None:
    context = ssl.create_default_context()
    if port == 465:
        with smtplib.SMTP_SSL(SMTP_HOST, port, timeout=timeout, context=context) as server:
            server.login(user, password)
            server.send_message(msg)
    else:
        with smtplib.SMTP(SMTP_HOST, port, timeout=timeout) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            server.login(user, password)
            server.send_message(msg)


def send_email(to: str, subject: str, text: str, attachment: bytes | None = None,
               attachment_name: str = "report.pdf", cfg: dict | None = None) -> str:
    cfg = cfg or config_from_env()
    if not cfg:
        raise MailError("Gmail is not configured. Set GMAIL_USER and GMAIL_APP_PASSWORD.")
    msg = build_message(cfg["user"], to, subject, text, attachment, attachment_name)
    failures = []
    for port in (465, 587):
        try:
            _attempt(port, msg, cfg["user"], cfg["password"])
            return str(msg["Message-ID"] or "sent")
        except smtplib.SMTPAuthenticationError as err:
            raise MailError("Gmail rejected the login. Check GMAIL_USER and the 16-character GMAIL_APP_PASSWORD.") from err
        except (OSError, smtplib.SMTPException) as err:
            failures.append(f"port {port}: {type(err).__name__}: {str(err)[:120]}")
    raise MailError("Could not reach smtp.gmail.com (" + "; ".join(failures) + ").")
