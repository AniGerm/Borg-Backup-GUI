"""SMTP helpers for sending backup protocol PDFs (stdlib only)."""

from __future__ import annotations

import mimetypes
import re
import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import formatdate, make_msgid, parseaddr
from pathlib import Path
from typing import Iterable, Sequence

DEFAULT_SUBJECT = "Backup {status}: {job} — {server} ({date})"
_EMAIL_SPLIT = re.compile(r"[,\s;]+")


@dataclass(frozen=True)
class SmtpSettings:
    host: str
    port: int = 587
    user: str = ""
    password: str = ""
    security: str = "starttls"  # starttls | ssl | none
    timeout: float = 30.0


class MailError(Exception):
    """Raised when a message cannot be sent."""


def parse_recipients(raw: str) -> list[str]:
    """Split a free-form recipient string (``,`` / ``;`` / whitespace) into unique addresses."""
    seen: set[str] = set()
    out: list[str] = []
    for part in _EMAIL_SPLIT.split(str(raw or "").strip()):
        addr = part.strip()
        if not addr or addr in seen:
            continue
        seen.add(addr)
        out.append(addr)
    return out


def render_subject(template: str, **fields: object) -> str:
    """Fill ``{placeholders}``; unknown keys stay as literal braces-safe text."""
    text = (template or DEFAULT_SUBJECT).strip() or DEFAULT_SUBJECT
    safe = {key: "" if value is None else str(value) for key, value in fields.items()}
    try:
        return text.format_map(_DefaultDict(safe))
    except Exception:
        return text


class _DefaultDict(dict[str, str]):
    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


def build_message(
    *,
    mail_from: str,
    mail_to: Sequence[str],
    subject: str,
    body: str,
    attachments: Iterable[str | Path] | None = None,
) -> EmailMessage:
    recipients = [str(addr).strip() for addr in mail_to if str(addr).strip()]
    if not mail_from.strip():
        raise MailError("Absender-Adresse fehlt.")
    if not recipients:
        raise MailError("Empfänger-Adresse fehlt.")

    msg = EmailMessage()
    msg["From"] = mail_from.strip()
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = subject.strip() or "(ohne Betreff)"
    msg["Date"] = formatdate(localtime=True)
    _, addr = parseaddr(mail_from.strip())
    domain = addr.rsplit("@", 1)[-1] if "@" in addr else "localhost"
    msg["Message-ID"] = make_msgid(domain=domain)
    msg.set_content(body or "")

    for raw in attachments or []:
        path = Path(raw)
        if not path.is_file():
            raise MailError(f"Anhang nicht gefunden: {path}")
        ctype, encoding = mimetypes.guess_type(str(path))
        if ctype is None or encoding is not None:
            maintype, subtype = "application", "octet-stream"
        else:
            maintype, subtype = ctype.split("/", 1)
        msg.add_attachment(
            path.read_bytes(),
            maintype=maintype,
            subtype=subtype,
            filename=path.name,
        )
    return msg


def looks_like_email(address: str) -> bool:
    text = (address or "").strip()
    if "<" in text and ">" in text:
        start = text.rfind("<") + 1
        end = text.rfind(">")
        text = text[start:end].strip()
    return "@" in text and "." in text.rsplit("@", 1)[-1] and " " not in text


def validate_recipients(raw: str | Sequence[str]) -> list[str]:
    """Parse recipients (``,`` / ``;`` / whitespace) and reject non-email entries."""
    recipients = parse_recipients(raw) if isinstance(raw, str) else [str(a).strip() for a in raw if str(a).strip()]
    if not recipients:
        raise MailError("Empfänger-Adresse fehlt.")
    bad = [addr for addr in recipients if not looks_like_email(addr)]
    if bad:
        raise MailError("Ungültige Empfänger-Adresse(n): " + ", ".join(bad))
    return recipients


def normalize_security(port: int, security: str) -> str:
    """Pick a working SMTP mode for common provider defaults (465=ssl, 587=starttls)."""
    mode = (security or "starttls").strip().lower() or "starttls"
    if mode not in {"starttls", "ssl", "none"}:
        raise MailError(f"Unbekannte SMTP-Sicherheit: {security}")
    if port == 465 and mode == "starttls":
        return "ssl"
    if port == 587 and mode == "ssl":
        return "starttls"
    return mode


def send_mail(
    settings: SmtpSettings,
    *,
    mail_from: str,
    mail_to: str | Sequence[str],
    subject: str,
    body: str,
    attachments: Iterable[str | Path] | None = None,
) -> None:
    """Send one message via SMTP. Raises :class:`MailError` on failure."""
    host = (settings.host or "").strip()
    if not host:
        raise MailError("SMTP-Host fehlt.")
    if not looks_like_email(mail_from):
        raise MailError(
            "Absender „Von“ muss eine E-Mail-Adresse sein "
            "(z. B. dieselbe wie der SMTP-Benutzer), kein Anzeigename allein."
        )

    recipients = validate_recipients(mail_to)
    msg = build_message(
        mail_from=mail_from,
        mail_to=recipients,
        subject=subject,
        body=body,
        attachments=attachments,
    )

    port = int(settings.port or 587)
    security = normalize_security(port, settings.security or "starttls")
    try:
        if security == "ssl":
            context = ssl.create_default_context()
            with smtplib.SMTP_SSL(host, port, timeout=settings.timeout, context=context) as smtp:
                _login_and_send(smtp, settings, msg, recipients)
        else:
            with smtplib.SMTP(host, port, timeout=settings.timeout) as smtp:
                smtp.ehlo()
                if security == "starttls":
                    context = ssl.create_default_context()
                    smtp.starttls(context=context)
                    smtp.ehlo()
                _login_and_send(smtp, settings, msg, recipients)
    except MailError:
        raise
    except smtplib.SMTPAuthenticationError as exc:
        raise MailError("SMTP-Anmeldung fehlgeschlagen (Benutzer/Passwort prüfen).") from exc
    except smtplib.SMTPException as exc:
        raise MailError(f"SMTP-Fehler: {exc}") from exc
    except OSError as exc:
        raise MailError(f"SMTP-Verbindung fehlgeschlagen: {exc}") from exc


def _login_and_send(
    smtp: smtplib.SMTP,
    settings: SmtpSettings,
    msg: EmailMessage,
    recipients: list[str],
) -> None:
    user = (settings.user or "").strip()
    if user:
        smtp.login(user, settings.password or "")
    smtp.send_message(msg, to_addrs=recipients)


def should_send_for_exit_code(
    exit_code: object,
    *,
    on_success: bool,
    on_warning: bool,
    on_failure: bool,
) -> bool:
    """Map Borg-ish exit codes to the configured mail triggers."""
    try:
        code = int(str(exit_code))
    except (TypeError, ValueError):
        return bool(on_failure)
    if code == 0:
        return bool(on_success)
    if code == 1:
        return bool(on_warning)
    return bool(on_failure)


def status_label_for_exit_code(exit_code: object) -> str:
    try:
        code = int(str(exit_code))
    except (TypeError, ValueError):
        return "unbekannt"
    if code == 0:
        return "OK"
    if code == 1:
        return "Warnung"
    return "Fehler"
