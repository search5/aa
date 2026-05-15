import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from avantfax.config import Config


def send_email(
    to: str,
    subject: str,
    body: str,
    from_addr: str | None = None,
) -> bool:
    if not to:
        return False

    if from_addr is None:
        from_addr = Config.MAIL_FROM

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = to
    msg.attach(MIMEText(body, "plain", "utf-8"))

    try:
        with smtplib.SMTP(Config.MAIL_SERVER, Config.MAIL_PORT, timeout=30) as server:
            if Config.MAIL_USE_TLS:
                server.starttls()
            if Config.MAIL_USERNAME and Config.MAIL_PASSWORD:
                server.login(Config.MAIL_USERNAME, Config.MAIL_PASSWORD)
            server.sendmail(from_addr, [to], msg.as_string())
        return True
    except Exception:
        return False


def send_fax_notification(
    to_email: str,
    fax_number: str,
    pages: int,
    fax_path: str,
    from_company: str | None = None,
) -> bool:
    if not to_email:
        return False

    subject = "New Fax Received"
    body = (
        f"A new fax has been received.\n\n"
        f"From: {from_company or 'Unknown'}\n"
        f"Fax Number: {fax_number}\n"
        f"Pages: {pages}\n"
        f"File: {fax_path}\n"
    )

    return send_email(to=to_email, subject=subject, body=body)
