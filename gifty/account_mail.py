import os
import smtplib
import ssl
from email.message import EmailMessage
from pathlib import Path

from flask import current_app


def local_mail():
    return current_app.config["APP_ENV"] == "development" and not os.getenv("SMTP_HOST")


def deliver(address, code, reset):
    subject = "Восстановление пароля" if reset else "Подтверждение почты"
    body = f"{subject} Gifty AI. Ваш код — {code}. Он действует 15 минут. Никому его не сообщайте."
    if current_app.testing:
        current_app.extensions.setdefault("outbox", []).append((address, code))
        return
    host = os.getenv("SMTP_HOST")
    if local_mail():
        folder = Path(current_app.instance_path) / "mail"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "latest.txt").write_text(f"{address}\n{body}", encoding="utf-8")
        return
    if not host:
        raise OSError("SMTP unavailable")
    message = EmailMessage()
    message["Subject"] = subject + " Gifty AI"
    message["To"] = address
    message["From"] = os.environ["SMTP_FROM"]
    message.set_content(body)
    with smtplib.SMTP_SSL(host, int(os.getenv("SMTP_PORT", "465")),
                           context=ssl.create_default_context(), timeout=8) as smtp:
        smtp.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        smtp.send_message(message)
