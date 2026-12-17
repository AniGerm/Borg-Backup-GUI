"""Tests for SMTP protocol mail helpers (no network)."""

from __future__ import annotations

from pathlib import Path

import pytest

import borg_mail as bm


def test_parse_recipients_splits_and_dedupes() -> None:
    assert bm.parse_recipients("a@example.com, b@example.com; a@example.com") == [
        "a@example.com",
        "b@example.com",
    ]
    assert bm.validate_recipients("a@example.com; b@example.com") == [
        "a@example.com",
        "b@example.com",
    ]
    with pytest.raises(bm.MailError, match="Ungültige"):
        bm.validate_recipients("a@example.com, nicht-gueltig")


def test_render_subject_placeholders() -> None:
    text = bm.render_subject(
        "Backup {status}: {job} — {server} ({date})",
        status="OK",
        job="System",
        server="host",
        date="17.12.2026",
    )
    assert text == "Backup OK: System — host (17.12.2026)"
    assert "{missing}" in bm.render_subject("x {missing} y")


def test_should_send_for_exit_code() -> None:
    assert bm.should_send_for_exit_code(0, on_success=True, on_warning=False, on_failure=False)
    assert not bm.should_send_for_exit_code(0, on_success=False, on_warning=True, on_failure=True)
    assert bm.should_send_for_exit_code(1, on_success=False, on_warning=True, on_failure=False)
    assert bm.should_send_for_exit_code(2, on_success=True, on_warning=True, on_failure=True)
    assert not bm.should_send_for_exit_code(2, on_success=True, on_warning=True, on_failure=False)


def test_build_message_with_pdf_attachment(tmp_path: Path) -> None:
    pdf = tmp_path / "backup-protokoll_test.pdf"
    pdf.write_bytes(b"%PDF-1.4 test")
    msg = bm.build_message(
        mail_from="backup@example.com",
        mail_to=["ops@example.com"],
        subject="Test",
        body="Hallo",
        attachments=[pdf],
    )
    assert msg["To"] == "ops@example.com"
    assert msg.get_content_type() == "multipart/mixed"
    filenames = [part.get_filename() for part in msg.iter_attachments()]
    assert filenames == ["backup-protokoll_test.pdf"]


def test_build_message_requires_addresses() -> None:
    with pytest.raises(bm.MailError):
        bm.build_message(mail_from="", mail_to=["a@b.c"], subject="x", body="")
    with pytest.raises(bm.MailError):
        bm.build_message(mail_from="a@b.c", mail_to=[], subject="x", body="")


def test_send_mail_uses_starttls_and_login(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []

    class FakeSMTP:
        def __init__(self, host, port, timeout=None):
            calls.append(f"connect:{host}:{port}")

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def ehlo(self):
            calls.append("ehlo")

        def starttls(self, context=None):
            calls.append("starttls")

        def login(self, user, password):
            calls.append(f"login:{user}:{password}")

        def send_message(self, msg, to_addrs=None):
            calls.append(f"send:{msg['Subject']}:{','.join(to_addrs or [])}")

    monkeypatch.setattr(bm.smtplib, "SMTP", FakeSMTP)
    bm.send_mail(
        bm.SmtpSettings(host="smtp.example.com", port=587, user="u", password="p", security="starttls"),
        mail_from="from@example.com",
        mail_to="to@example.com",
        subject="Betreff",
        body="Text",
    )
    assert "starttls" in calls
    assert "login:u:p" in calls
    assert any(c.startswith("send:Betreff:") for c in calls)


def test_status_label_for_exit_code() -> None:
    assert bm.status_label_for_exit_code(0) == "OK"
    assert bm.status_label_for_exit_code(1) == "Warnung"
    assert bm.status_label_for_exit_code(99) == "Fehler"


def test_normalize_security_for_common_ports() -> None:
    assert bm.normalize_security(465, "starttls") == "ssl"
    assert bm.normalize_security(587, "ssl") == "starttls"
    assert bm.normalize_security(465, "ssl") == "ssl"


def test_looks_like_email() -> None:
    assert bm.looks_like_email("server@example.com")
    assert bm.looks_like_email("Name <server@example.com>")
    assert not bm.looks_like_email("Server_Südweg")
