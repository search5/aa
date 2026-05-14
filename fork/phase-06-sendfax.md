# Phase 6 — 팩스 전송 (Send Fax)

## 목표
파일 업로드, 커버 페이지 선택, 수신자 지정 후 HylaFAX `sendfax` 명령으로 팩스를 전송한다.
배포 목록(Distribution List) 전송도 지원한다.

---

## 생성할 파일 목록

```
src/avantfax/
├── sendfax/
│   ├── __init__.py
│   ├── routes.py
│   ├── forms.py
│   ├── hylafax.py       # HylaFAX CLI 래퍼
│   └── upload.py        # 파일 업로드 유효성 검사
└── templates/
    └── sendfax/
        ├── index.html
        └── coverpage_preview.html

tests/unit/
├── test_sendfax_routes.py
├── test_sendfax_hylafax.py
└── test_sendfax_upload.py
```

---

## 허용 파일 형식

| 형식 | MIME | 설명 |
|------|------|------|
| PDF | application/pdf | |
| TIFF | image/tiff | |
| PS | application/postscript | |

최대 파일 크기: 20MB (config에서 조정 가능)

---

## URL 구조

| Method | URL | 설명 |
|--------|-----|------|
| GET | `/sendfax/` | 팩스 전송 폼 |
| POST | `/sendfax/send` | 팩스 전송 처리 |
| GET | `/sendfax/status/<job_id>` | 전송 상태 조회 |

---

## 구현 상세

### `src/avantfax/sendfax/hylafax.py`
```python
"""
HylaFAX sendfax CLI 래퍼.
subprocess를 사용하며, 테스트 시 mock 가능하도록 함수로 분리한다.
"""
import subprocess
import shlex
from dataclasses import dataclass

@dataclass
class FaxJob:
    job_id: str
    fax_number: str
    file_path: str
    cover_path: str | None = None
    modem: str | None = None

def submit_fax(
    file_path: str,
    fax_number: str,
    cover_path: str | None = None,
    modem: str | None = None,
    host: str = "localhost",
    port: int = 4559,
) -> str:
    """
    HylaFAX에 팩스 전송 작업을 제출하고 job_id를 반환한다.
    실패 시 RuntimeError를 발생시킨다.
    """
    cmd = ["sendfax", "-h", host, "-n", "-d", fax_number]
    if cover_path:
        cmd += ["-c", cover_path]
    if modem:
        cmd += ["-m", modem]
    cmd.append(file_path)

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if result.returncode != 0:
        raise RuntimeError(f"sendfax failed: {result.stderr}")

    # 출력에서 job_id 파싱 (예: "request id is 42 (group id 42)")
    return _parse_job_id(result.stdout)

def _parse_job_id(output: str) -> str:
    import re
    match = re.search(r"request id is (\d+)", output)
    if match:
        return match.group(1)
    return "unknown"

def check_job_status(job_id: str, host: str = "localhost") -> dict:
    """faxstat 명령으로 작업 상태 조회"""
    result = subprocess.run(
        ["faxstat", "-h", host, "-s"],
        capture_output=True, text=True, timeout=10
    )
    # job_id를 포함한 줄 파싱
    for line in result.stdout.splitlines():
        if job_id in line:
            return {"job_id": job_id, "status": _parse_status_line(line)}
    return {"job_id": job_id, "status": "unknown"}

def _parse_status_line(line: str) -> str:
    parts = line.split()
    return parts[-1] if parts else "unknown"
```

### `src/avantfax/sendfax/upload.py`
```python
"""파일 업로드 유효성 검사 및 임시 저장"""
import os
import uuid
from pathlib import Path
from werkzeug.datastructures import FileStorage

ALLOWED_MIMES = {
    "application/pdf",
    "image/tiff",
    "image/tif",
    "application/postscript",
}
MAX_SIZE_BYTES = 20 * 1024 * 1024  # 20MB

class UploadError(ValueError):
    pass

def validate_and_save(file: FileStorage, upload_dir: Path) -> str:
    """
    파일 유효성 검사 후 임시 디렉터리에 저장.
    저장된 파일의 절대 경로를 반환한다.
    """
    if not file or not file.filename:
        raise UploadError("No file provided.")

    content = file.read()
    if len(content) > MAX_SIZE_BYTES:
        raise UploadError("File exceeds maximum size of 20MB.")
    if len(content) == 0:
        raise UploadError("Empty file.")

    mime = _detect_mime(content, file.filename)
    if mime not in ALLOWED_MIMES:
        raise UploadError(f"Unsupported file type: {mime}")

    ext = Path(file.filename).suffix.lower() or ".bin"
    dest = upload_dir / f"{uuid.uuid4()}{ext}"
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(content)
    return str(dest)

def _detect_mime(content: bytes, filename: str) -> str:
    """파일 헤더 매직 바이트로 MIME 타입 판별"""
    if content[:4] == b"%PDF":
        return "application/pdf"
    if content[:4] in (b"II*\x00", b"MM\x00*"):
        return "image/tiff"
    if content[:2] == b"%!":
        return "application/postscript"
    # 확장자 기반 폴백
    ext = Path(filename).suffix.lower()
    return {".pdf": "application/pdf", ".tif": "image/tiff",
            ".tiff": "image/tiff", ".ps": "application/postscript"}.get(ext, "")
```

### `src/avantfax/sendfax/forms.py`
```python
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileRequired
from wtforms import StringField, SelectField, SelectMultipleField
from wtforms.validators import DataRequired

class SendFaxForm(FlaskForm):
    fax_file = FileField("Fax Document", validators=[FileRequired()])
    fax_number = StringField("Fax Number")   # 수동 입력 (addressbook 선택 시 비워도 됨)
    address_book_fax_id = SelectField("Address Book", coerce=int, choices=[], default=0)
    cover_id = SelectField("Cover Page", coerce=int, choices=[(0, "No cover")])
    modem = SelectField("Modem", choices=[("any", "Any")])
```

### `src/avantfax/sendfax/routes.py`
```python
from flask import render_template, redirect, url_for, request, flash, current_app
from pathlib import Path
from avantfax.extensions import db
from avantfax.models.fax import Fax
from avantfax.models.address_book import AddressBookFax
from avantfax.models.cover import CoverPage
from avantfax.models.modem import Modem
from avantfax.auth.decorators import login_required
from avantfax.auth.utils import get_current_user
from .forms import SendFaxForm
from .upload import validate_and_save, UploadError
from .hylafax import submit_fax
from . import sendfax_bp
from datetime import datetime, timezone

@sendfax_bp.get("/")
@login_required
def index():
    form = _build_form()
    return render_template("sendfax/index.html", form=form)

@sendfax_bp.post("/send")
@login_required
def send():
    form = _build_form()
    if not form.validate_on_submit():
        return render_template("sendfax/index.html", form=form), 400

    # 파일 저장
    upload_dir = Path(current_app.config.get("UPLOAD_DIR", "/tmp/avantfax_uploads"))
    try:
        file_path = validate_and_save(form.fax_file.data, upload_dir)
    except UploadError as e:
        flash(str(e), "error")
        return render_template("sendfax/index.html", form=form), 400

    # 수신자 결정
    fax_number = _resolve_fax_number(form)
    if not fax_number:
        flash("Fax number is required.", "error")
        return render_template("sendfax/index.html", form=form), 400

    # 커버 페이지
    cover_path = _resolve_cover(form.cover_id.data)

    # HylaFAX 전송
    try:
        job_id = submit_fax(file_path, fax_number, cover_path=cover_path)
    except RuntimeError as e:
        flash(f"Fax transmission failed: {e}", "error")
        return render_template("sendfax/index.html", form=form), 500

    # DB 기록
    user = get_current_user()
    fax = Fax(
        fax_path=file_path,
        orig_fax_num=fax_number,
        is_inbox=False,
        user_id=user.id,
        last_operation=datetime.now(timezone.utc),
        description=f"HylaFAX job {job_id}",
    )
    db.session.add(fax)
    db.session.commit()

    flash(f"Fax submitted successfully (job {job_id}).", "success")
    return redirect(url_for("outbox.index"))

def _build_form() -> SendFaxForm:
    form = SendFaxForm()
    form.address_book_fax_id.choices = [(0, "— manual entry —")] + [
        (f.id, f"{f.to_person or ''} ({f.fax_number})")
        for f in db.session.scalars(db.select(AddressBookFax))
    ]
    form.cover_id.choices = [(0, "No cover")] + [
        (c.id, c.title) for c in db.session.scalars(db.select(CoverPage))
    ]
    form.modem.choices = [("any", "Any")] + [
        (m.device, m.alias or m.device)
        for m in db.session.scalars(db.select(Modem))
    ]
    return form

def _resolve_fax_number(form: SendFaxForm) -> str:
    if form.address_book_fax_id.data:
        contact = db.get_or_404(AddressBookFax, form.address_book_fax_id.data)
        return contact.fax_number
    return form.fax_number.data or ""

def _resolve_cover(cover_id: int) -> str | None:
    if not cover_id:
        return None
    cover = db.session.get(CoverPage, cover_id)
    if cover:
        return f"/etc/avantfax/covers/{cover.file}"
    return None
```

---

## 테스트 (TDD — 먼저 작성)

### `tests/unit/test_sendfax_upload.py`
```python
import io
import pytest
from avantfax.sendfax.upload import validate_and_save, UploadError
from werkzeug.datastructures import FileStorage
from pathlib import Path

def make_file(content: bytes, filename: str) -> FileStorage:
    return FileStorage(stream=io.BytesIO(content), filename=filename)

class TestValidateAndSave:
    def test_valid_pdf(self, tmp_path):
        f = make_file(b"%PDF-1.4 content here", "test.pdf")
        path = validate_and_save(f, tmp_path)
        assert Path(path).exists()
        assert path.endswith(".pdf")

    def test_valid_tiff(self, tmp_path):
        f = make_file(b"II*\x00 tiff content", "test.tif")
        path = validate_and_save(f, tmp_path)
        assert Path(path).exists()

    def test_empty_file_raises(self, tmp_path):
        f = make_file(b"", "empty.pdf")
        with pytest.raises(UploadError, match="Empty file"):
            validate_and_save(f, tmp_path)

    def test_no_file_raises(self, tmp_path):
        f = make_file(b"", "")
        f.filename = ""
        with pytest.raises(UploadError, match="No file"):
            validate_and_save(f, tmp_path)

    def test_unsupported_mime_raises(self, tmp_path):
        f = make_file(b"GIF89a", "image.gif")
        with pytest.raises(UploadError, match="Unsupported"):
            validate_and_save(f, tmp_path)

    def test_oversized_file_raises(self, tmp_path):
        content = b"A" * (21 * 1024 * 1024)  # 21MB
        f = make_file(content, "big.pdf")
        with pytest.raises(UploadError, match="exceeds"):
            validate_and_save(f, tmp_path)
```

### `tests/unit/test_sendfax_hylafax.py`
```python
from unittest.mock import patch, MagicMock
from avantfax.sendfax.hylafax import submit_fax, _parse_job_id
import pytest

class TestParseJobId:
    def test_parses_standard_output(self):
        output = "request id is 42 (group id 42) for host localhost\n"
        assert _parse_job_id(output) == "42"

    def test_returns_unknown_on_no_match(self):
        assert _parse_job_id("some other output") == "unknown"

class TestSubmitFax:
    def test_returns_job_id_on_success(self):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "request id is 7 (group id 7)\n"
        mock_result.stderr = ""

        with patch("subprocess.run", return_value=mock_result):
            job_id = submit_fax("/tmp/test.pdf", "+821012345678")
        assert job_id == "7"

    def test_raises_on_nonzero_returncode(self):
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stderr = "sendfax: error connecting to HylaFAX server"

        with patch("subprocess.run", return_value=mock_result):
            with pytest.raises(RuntimeError, match="sendfax failed"):
                submit_fax("/tmp/test.pdf", "+821012345678")

    def test_includes_cover_in_command(self):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "request id is 1\n"

        with patch("subprocess.run", return_value=mock_result) as mock_run:
            submit_fax("/tmp/test.pdf", "+1234", cover_path="/etc/covers/cover.ps")
            cmd = mock_run.call_args[0][0]
            assert "-c" in cmd
            assert "/etc/covers/cover.ps" in cmd
```

### `tests/unit/test_sendfax_routes.py`
```python
class TestSendFaxRoutes:
    def test_get_form_requires_login(self, client):
        resp = client.get("/sendfax/")
        assert resp.status_code == 302

    def test_get_form_logged_in(self, auth_client):
        resp = auth_client.get("/sendfax/")
        assert resp.status_code == 200

    def test_send_without_file_returns_400(self, auth_client):
        resp = auth_client.post("/sendfax/send", data={"fax_number": "+821012345678"})
        assert resp.status_code == 400

    def test_send_success(self, auth_client, tmp_path):
        import io
        from unittest.mock import patch
        pdf_content = b"%PDF-1.4 fake"
        with patch("avantfax.sendfax.routes.submit_fax", return_value="42"), \
             patch("avantfax.sendfax.routes.validate_and_save",
                   return_value=str(tmp_path / "test.pdf")):
            resp = auth_client.post("/sendfax/send", data={
                "fax_number": "+821012345678",
                "cover_id": 0,
                "modem": "any",
                "fax_file": (io.BytesIO(pdf_content), "test.pdf"),
            }, content_type="multipart/form-data", follow_redirects=False)
        assert resp.status_code == 302

    def test_hylafax_error_returns_500(self, auth_client, tmp_path):
        from unittest.mock import patch
        with patch("avantfax.sendfax.routes.submit_fax",
                   side_effect=RuntimeError("connection failed")), \
             patch("avantfax.sendfax.routes.validate_and_save",
                   return_value=str(tmp_path / "test.pdf")):
            resp = auth_client.post("/sendfax/send", data={
                "fax_number": "+821012345678",
                "cover_id": 0,
                "modem": "any",
                "fax_file": (b"%PDF fake", "test.pdf"),
            }, content_type="multipart/form-data")
        assert resp.status_code == 500
```

---

## 완료 기준
- [ ] 파일 업로드 유효성 검사 (타입, 크기, 빈 파일)
- [ ] HylaFAX `sendfax` 명령 래퍼 단위 테스트 통과
- [ ] 전송 성공 시 `Fax` 레코드 DB 저장
- [ ] 커버 페이지, 모뎀 선택 동작
- [ ] 배포 목록 전송 (Phase 7 주소록 완료 후 연동)
- [ ] 모든 테스트 통과 + 커버리지 90% 이상
