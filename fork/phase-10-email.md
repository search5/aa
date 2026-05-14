# Phase 10 — 이메일 연동 (Email Integration)

## 목표
팩스 수신/발신 알림 이메일과 이메일→팩스 처리를 구현한다.
SMTP 발송, 이메일 파싱, 알림 트리거를 포함한다.

---

## 생성할 파일 목록

```
src/avantfax/
├── mail/
│   ├── __init__.py
│   ├── mailer.py        # SMTP 발송 래퍼
│   └── email2fax.py     # 이메일→팩스 수신 파서
└── templates/
    └── mail/
        ├── fax_received.html   # 수신 알림 이메일 본문 (HTML)
        ├── fax_received.txt    # 수신 알림 이메일 본문 (텍스트)
        └── password_reset.html

tests/unit/
├── test_mailer.py
└── test_email2fax.py
```

---

## 구현 상세

### `src/avantfax/mail/mailer.py`
```python
"""
SMTP 이메일 발송 래퍼.
Flask 앱 설정(MAIL_*)에서 SMTP 연결 정보를 읽는다.
"""
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
from flask import current_app, render_template
from dataclasses import dataclass, field

@dataclass
class MailMessage:
    to: list[str]
    subject: str
    body_text: str = ""
    body_html: str = ""
    attachments: list[str] = field(default_factory=list)  # 파일 경로 목록

def send_mail(message: MailMessage) -> None:
    """
    설정된 SMTP 서버로 이메일을 발송한다.
    실패 시 예외를 발생시키며, 호출자가 처리해야 한다.
    """
    cfg = current_app.config

    msg = MIMEMultipart("alternative")
    msg["Subject"] = message.subject
    msg["From"] = cfg.get("MAIL_FROM", "avantfax@localhost")
    msg["To"] = ", ".join(message.to)

    if message.body_text:
        msg.attach(MIMEText(message.body_text, "plain", "utf-8"))
    if message.body_html:
        msg.attach(MIMEText(message.body_html, "html", "utf-8"))

    for file_path in message.attachments:
        _attach_file(msg, file_path)

    server = cfg.get("MAIL_SERVER", "localhost")
    port = int(cfg.get("MAIL_PORT", 25))
    use_tls = cfg.get("MAIL_USE_TLS", False)
    username = cfg.get("MAIL_USERNAME", "")
    password = cfg.get("MAIL_PASSWORD", "")

    with smtplib.SMTP(server, port, timeout=10) as smtp:
        if use_tls:
            smtp.starttls()
        if username:
            smtp.login(username, password)
        smtp.sendmail(msg["From"], message.to, msg.as_string())

def _attach_file(msg: MIMEMultipart, file_path: str) -> None:
    path = Path(file_path)
    part = MIMEBase("application", "octet-stream")
    part.set_payload(path.read_bytes())
    encoders.encode_base64(part)
    part.add_header("Content-Disposition", "attachment", filename=path.name)
    msg.attach(part)

# ── 알림 이메일 발송 함수들 ───────────────────────────────────

def send_fax_received_notification(
    recipient_email: str,
    fax_path: str,
    orig_fax_num: str,
    pages: int,
    attach_tiff: bool = False,
) -> None:
    """팩스 수신 알림 이메일 발송"""
    body_text = render_template(
        "mail/fax_received.txt",
        orig_fax_num=orig_fax_num, pages=pages
    )
    body_html = render_template(
        "mail/fax_received.html",
        orig_fax_num=orig_fax_num, pages=pages
    )
    attachments = [fax_path] if attach_tiff else []
    send_mail(MailMessage(
        to=[recipient_email],
        subject=f"Fax received from {orig_fax_num} ({pages} pages)",
        body_text=body_text,
        body_html=body_html,
        attachments=attachments,
    ))

def send_password_reset(recipient_email: str, token: str) -> None:
    """비밀번호 재설정 링크 이메일 발송"""
    from flask import url_for
    reset_url = url_for("auth.reset_password", token=token, _external=True)
    body_text = f"Click this link to reset your password:\n{reset_url}\n\nThis link expires in 1 hour."
    body_html = render_template("mail/password_reset.html", reset_url=reset_url)
    send_mail(MailMessage(
        to=[recipient_email],
        subject="AvantFAX — Password Reset",
        body_text=body_text,
        body_html=body_html,
    ))
```

### `src/avantfax/mail/email2fax.py`
```python
"""
이메일→팩스 변환 파서.
email2fax 기능: 이메일 수신 시 첨부파일을 팩스로 전송한다.

사용법:
    python -m avantfax.mail.email2fax < /path/to/email.eml

또는 MTA에서 파이프로 연결:
    | uv run python -m avantfax.mail.email2fax
"""
import sys
import email
import tempfile
from pathlib import Path
from email.message import Message

ALLOWED_TYPES = {"application/pdf", "image/tiff", "application/postscript"}

def parse_email(raw: bytes) -> Message:
    return email.message_from_bytes(raw)

def extract_fax_number(msg: Message) -> str | None:
    """
    To 헤더에서 팩스 번호를 추출한다.
    형식: <fax_number>@<domain> 또는 To: +82101234567 <...>
    """
    to_header = msg.get("To", "")
    import re
    # 형식: 01012345678@fax.example.com
    match = re.search(r"([+\d]{7,20})@", to_header)
    if match:
        return match.group(1)
    # 형식: "+821012345678" <...>
    match = re.search(r'"?([+\d]{7,20})"?\s*<', to_header)
    if match:
        return match.group(1)
    return None

def extract_attachments(msg: Message, dest_dir: Path) -> list[str]:
    """이메일에서 허용된 타입의 첨부파일을 추출하여 저장. 경로 목록 반환."""
    paths = []
    for part in msg.walk():
        content_type = part.get_content_type()
        if content_type not in ALLOWED_TYPES:
            continue
        payload = part.get_payload(decode=True)
        if not payload:
            continue
        filename = part.get_filename() or f"attachment.{content_type.split('/')[-1]}"
        dest = dest_dir / filename
        dest.write_bytes(payload)
        paths.append(str(dest))
    return paths

def process_email(raw: bytes) -> dict:
    """
    이메일을 파싱하여 첨부파일을 팩스로 전송한다.
    결과를 dict로 반환: {"fax_number": ..., "files": [...], "job_ids": [...]}
    """
    msg = parse_email(raw)
    fax_number = extract_fax_number(msg)
    if not fax_number:
        return {"error": "Could not extract fax number from email headers."}

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        files = extract_attachments(msg, tmp_path)
        if not files:
            return {"error": "No valid attachments found."}

        from avantfax.sendfax.hylafax import submit_fax
        job_ids = []
        for file_path in files:
            try:
                job_id = submit_fax(file_path, fax_number)
                job_ids.append(job_id)
            except RuntimeError as e:
                return {"error": str(e)}

    return {"fax_number": fax_number, "files": files, "job_ids": job_ids}

if __name__ == "__main__":
    raw = sys.stdin.buffer.read()
    result = process_email(raw)
    if "error" in result:
        print(f"ERROR: {result['error']}", file=sys.stderr)
        sys.exit(1)
    print(f"Sent to {result['fax_number']}: jobs {result['job_ids']}")
```

---

## 팩스 수신 알림 트리거

`avantfax/includes/faxrcvd.php`에 해당하는 수신 훅을 HylaFAX에 등록한다:

### `src/avantfax/tools/faxrcvd.py` (HylaFAX 훅 스크립트)
```python
#!/usr/bin/env python3
"""
HylaFAX의 faxrcvd 이벤트 훅.
HylaFAX는 팩스 수신 시 이 스크립트를 호출한다:
  faxrcvd <file> <devid> <commid> <error> <orignum>

등록 방법 (HylaFAX 설정에서):
  FaxRcvdCmd: /path/to/faxrcvd.py
"""
import sys
import os

def main():
    if len(sys.argv) < 5:
        print("Usage: faxrcvd <file> <devid> <commid> <error> [orignum]", file=sys.stderr)
        sys.exit(1)

    fax_file = sys.argv[1]   # 예: recvq/fax00001.tif
    devid = sys.argv[2]
    commid = sys.argv[3]
    error = sys.argv[4]
    orig_num = sys.argv[5] if len(sys.argv) > 5 else "unknown"

    # Flask 앱 컨텍스트 안에서 DB 및 이메일 처리
    from avantfax.app import create_app
    from avantfax.extensions import db
    from avantfax.models.fax import Fax
    from avantfax.models.routing import DIDRoute
    from avantfax.mail.mailer import send_fax_received_notification
    from datetime import datetime, timezone

    app = create_app(os.environ.get("FLASK_ENV", "production"))
    with app.app_context():
        fax = Fax(
            fax_path=fax_file,
            orig_fax_num=orig_num,
            modem_dev=devid,
            is_inbox=True,
            is_archived=False,
            last_operation=datetime.now(timezone.utc),
        )
        db.session.add(fax)
        db.session.commit()

        # DID 라우팅 → 알림 이메일
        did_route = db.session.scalars(
            db.select(DIDRoute).where(DIDRoute.route_code == commid)
        ).first()
        if did_route and did_route.contact:
            try:
                send_fax_received_notification(
                    did_route.contact, fax_file, orig_num,
                    fax.pages or 0
                )
            except Exception as e:
                print(f"Email notification failed: {e}", file=sys.stderr)

if __name__ == "__main__":
    main()
```

---

## 테스트 (TDD — 먼저 작성)

### `tests/unit/test_mailer.py`
```python
import pytest
from unittest.mock import patch, MagicMock, call
from avantfax.mail.mailer import send_mail, MailMessage, send_fax_received_notification

class TestSendMail:
    def test_sends_to_recipient(self, app):
        with app.app_context():
            with patch("smtplib.SMTP") as MockSMTP:
                instance = MockSMTP.return_value.__enter__.return_value
                send_mail(MailMessage(
                    to=["user@example.com"],
                    subject="Test",
                    body_text="Hello",
                ))
                assert instance.sendmail.called
                args = instance.sendmail.call_args[0]
                assert "user@example.com" in args[1]

    def test_connects_to_configured_server(self, app):
        with app.app_context():
            with patch("smtplib.SMTP") as MockSMTP:
                instance = MockSMTP.return_value.__enter__.return_value
                send_mail(MailMessage(to=["x@x.com"], subject="S"))
                MockSMTP.assert_called_once()
                host, port = MockSMTP.call_args[0][:2]
                assert host == app.config.get("MAIL_SERVER", "localhost")

    def test_attaches_file(self, app, tmp_path):
        with app.app_context():
            test_file = tmp_path / "test.pdf"
            test_file.write_bytes(b"%PDF content")
            with patch("smtplib.SMTP") as MockSMTP:
                instance = MockSMTP.return_value.__enter__.return_value
                send_mail(MailMessage(
                    to=["x@x.com"], subject="With attachment",
                    attachments=[str(test_file)]
                ))
                # 실제 발송된 메시지에 첨부파일 포함 여부 확인
                msg_str = instance.sendmail.call_args[0][2]
                assert "test.pdf" in msg_str

    def test_smtp_error_propagates(self, app):
        with app.app_context():
            with patch("smtplib.SMTP", side_effect=ConnectionRefusedError):
                with pytest.raises(ConnectionRefusedError):
                    send_mail(MailMessage(to=["x@x.com"], subject="Fail"))

class TestSendFaxReceivedNotification:
    def test_calls_send_mail_with_correct_subject(self, app):
        with app.app_context():
            with patch("avantfax.mail.mailer.send_mail") as mock_send:
                send_fax_received_notification(
                    "admin@example.com", "/faxes/fax001.tif", "+821012345678", 3
                )
                assert mock_send.called
                msg = mock_send.call_args[0][0]
                assert "+821012345678" in msg.subject
                assert "3" in msg.subject
```

### `tests/unit/test_email2fax.py`
```python
import email
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from email import encoders
from pathlib import Path
import pytest
from avantfax.mail.email2fax import (
    parse_email, extract_fax_number, extract_attachments, process_email
)

def make_email(to: str, attachments: list[tuple[str, bytes, str]] = None) -> bytes:
    """테스트용 이메일 메시지 생성"""
    msg = MIMEMultipart()
    msg["To"] = to
    msg["From"] = "sender@example.com"
    msg["Subject"] = "Fax"
    msg.attach(MIMEText("Please send this fax.", "plain"))

    for filename, content, mime in (attachments or []):
        part = MIMEBase(*mime.split("/"))
        part.set_payload(content)
        encoders.encode_base64(part)
        part.add_header("Content-Disposition", "attachment", filename=filename)
        msg.attach(part)

    return msg.as_bytes()

class TestExtractFaxNumber:
    def test_extracts_from_to_header_email_format(self):
        raw = make_email(to="+821012345678@fax.example.com")
        msg = parse_email(raw)
        assert extract_fax_number(msg) == "+821012345678"

    def test_returns_none_when_no_fax_number(self):
        raw = make_email(to="user@example.com")
        msg = parse_email(raw)
        assert extract_fax_number(msg) is None

class TestExtractAttachments:
    def test_extracts_pdf_attachment(self, tmp_path):
        pdf_content = b"%PDF-1.4 fake pdf"
        raw = make_email(
            to="+1234@fax.example.com",
            attachments=[("doc.pdf", pdf_content, "application/pdf")]
        )
        msg = parse_email(raw)
        paths = extract_attachments(msg, tmp_path)
        assert len(paths) == 1
        assert Path(paths[0]).read_bytes() == pdf_content

    def test_skips_non_fax_attachments(self, tmp_path):
        raw = make_email(
            to="+1234@fax.example.com",
            attachments=[("image.jpg", b"\xff\xd8\xff", "image/jpeg")]
        )
        msg = parse_email(raw)
        paths = extract_attachments(msg, tmp_path)
        assert len(paths) == 0

    def test_extracts_tiff_attachment(self, tmp_path):
        raw = make_email(
            to="+1234@fax.example.com",
            attachments=[("fax.tif", b"II*\x00 tiff", "image/tiff")]
        )
        msg = parse_email(raw)
        paths = extract_attachments(msg, tmp_path)
        assert len(paths) == 1

class TestProcessEmail:
    def test_returns_error_without_fax_number(self):
        raw = make_email(to="user@example.com")
        result = process_email(raw)
        assert "error" in result

    def test_returns_error_without_attachments(self):
        raw = make_email(to="+1234@fax.example.com")
        result = process_email(raw)
        assert "error" in result

    def test_submits_fax_on_valid_email(self):
        from unittest.mock import patch
        raw = make_email(
            to="+821012345678@fax.example.com",
            attachments=[("doc.pdf", b"%PDF-1.4 fake", "application/pdf")]
        )
        with patch("avantfax.mail.email2fax.submit_fax", return_value="99") as mock_submit:
            result = process_email(raw)
        assert "error" not in result
        assert result["fax_number"] == "+821012345678"
        assert "99" in result["job_ids"]
```

---

## 완료 기준
- [ ] SMTP 이메일 발송 정상 동작 (mock 확인)
- [ ] 팩스 수신 알림 이메일 발송
- [ ] 비밀번호 재설정 이메일 발송
- [ ] 이메일→팩스 파서: To 헤더에서 팩스 번호 추출
- [ ] 이메일→팩스 파서: PDF/TIFF 첨부파일 추출
- [ ] 이메일→팩스 파서: HylaFAX 전송 연동
- [ ] faxrcvd.py 훅 스크립트 DB 기록 동작
- [ ] 모든 테스트 통과 + 커버리지 90% 이상
