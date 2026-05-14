# Phase 5 — 팩스 보기 (Fax View)

## 목표
TIFF 팩스 파일을 PNG로 변환하여 브라우저에서 보여주고, PDF 다운로드, 페이지 회전, 재전송 기능을 구현한다.

---

## 생성할 파일 목록

```
src/avantfax/
├── fax_view/
│   ├── __init__.py
│   └── routes.py
├── fax_view/converter.py    # TIFF→PNG 변환 로직
└── templates/
    └── fax_view/
        ├── view.html
        └── txreport.html

tests/unit/
├── test_fax_view_routes.py
└── test_fax_converter.py
```

---

## URL 구조

| Method | URL | 설명 |
|--------|-----|------|
| GET | `/fax/<id>/view` | 팩스 뷰어 페이지 |
| GET | `/fax/<id>/page/<int:page>` | 특정 페이지 PNG 이미지 (AJAX) |
| GET | `/fax/<id>/pdf` | PDF 다운로드 |
| POST | `/fax/<id>/rotate/<int:page>` | 특정 페이지 90° 회전 |
| POST | `/fax/<id>/refax` | 동일 번호로 재전송 |
| GET | `/fax/<id>/txreport` | 전송 보고서 |

---

## 구현 상세

### `src/avantfax/fax_view/converter.py`
```python
"""
TIFF 멀티페이지 파일을 PNG 이미지로 변환한다.
Pillow의 TiffImagePlugin을 사용하며, 각 페이지를 독립 PNG로 저장한다.
"""
import io
from pathlib import Path
from PIL import Image, TiffImagePlugin

CACHE_DIR = Path("/tmp/avantfax_cache")

def get_page_count(tiff_path: str) -> int:
    """TIFF 파일의 페이지 수 반환"""
    try:
        with Image.open(tiff_path) as img:
            count = 0
            while True:
                count += 1
                try:
                    img.seek(count)
                except EOFError:
                    break
            return count
    except FileNotFoundError:
        return 0

def tiff_page_to_png(tiff_path: str, page: int, rotate: int = 0) -> bytes:
    """
    TIFF의 특정 페이지를 PNG bytes로 반환.
    rotate: 0, 90, 180, 270 (시계방향 도)
    """
    with Image.open(tiff_path) as img:
        img.seek(page)
        frame = img.copy().convert("RGB")
        if rotate:
            frame = frame.rotate(-rotate, expand=True)
        buf = io.BytesIO()
        frame.save(buf, format="PNG")
        return buf.getvalue()

def get_rotation(fax_id: int, page: int) -> int:
    """DB나 캐시에서 해당 페이지의 현재 회전값을 조회"""
    # TODO: FaxPageRotation 모델 또는 캐시 활용
    return 0

def set_rotation(fax_id: int, page: int, angle: int) -> None:
    """회전값 저장 (현재 각도 + 90°)"""
    pass  # TODO
```

### `src/avantfax/fax_view/routes.py`
```python
from flask import send_file, abort, render_template, request, redirect, url_for
from avantfax.extensions import db
from avantfax.models.fax import Fax
from avantfax.auth.decorators import login_required
from .converter import tiff_page_to_png, get_page_count, get_rotation, set_rotation
import io
from . import fax_view_bp

@fax_view_bp.get("/<int:fax_id>/view")
@login_required
def view(fax_id: int):
    fax = db.get_or_404(Fax, fax_id)
    page_count = get_page_count(fax.fax_path)
    if page_count == 0:
        abort(404)
    return render_template("fax_view/view.html", fax=fax, page_count=page_count)

@fax_view_bp.get("/<int:fax_id>/page/<int:page>")
@login_required
def page_image(fax_id: int, page: int):
    fax = db.get_or_404(Fax, fax_id)
    rotate = get_rotation(fax_id, page)
    try:
        png_bytes = tiff_page_to_png(fax.fax_path, page, rotate)
    except (FileNotFoundError, EOFError):
        abort(404)
    return send_file(io.BytesIO(png_bytes), mimetype="image/png")

@fax_view_bp.get("/<int:fax_id>/pdf")
@login_required
def download_pdf(fax_id: int):
    fax = db.get_or_404(Fax, fax_id)
    path = fax.fax_path
    if path.endswith(".tif") or path.endswith(".tiff"):
        pdf_bytes = _tiff_to_pdf(path)
        return send_file(io.BytesIO(pdf_bytes), mimetype="application/pdf",
                         download_name=f"fax_{fax_id}.pdf")
    return send_file(path, mimetype="application/pdf")

@fax_view_bp.post("/<int:fax_id>/rotate/<int:page>")
@login_required
def rotate(fax_id: int, page: int):
    fax = db.get_or_404(Fax, fax_id)
    current = get_rotation(fax_id, page)
    set_rotation(fax_id, page, (current + 90) % 360)
    return {"status": "ok", "rotation": (current + 90) % 360}

@fax_view_bp.post("/<int:fax_id>/refax")
@login_required
def refax(fax_id: int):
    fax = db.get_or_404(Fax, fax_id)
    if not fax.orig_fax_num:
        abort(400)
    from avantfax.sendfax.hylafax import submit_fax
    job_id = submit_fax(fax.fax_path, fax.orig_fax_num)
    return redirect(url_for("outbox.index"))

@fax_view_bp.get("/<int:fax_id>/txreport")
@login_required
def txreport(fax_id: int):
    fax = db.get_or_404(Fax, fax_id)
    return render_template("fax_view/txreport.html", fax=fax)

def _tiff_to_pdf(tiff_path: str) -> bytes:
    """TIFF를 PDF로 변환 (Pillow 사용)"""
    from PIL import Image
    import io
    images = []
    with Image.open(tiff_path) as img:
        for i in range(getattr(img, "n_frames", 1)):
            img.seek(i)
            images.append(img.copy().convert("RGB"))
    buf = io.BytesIO()
    if images:
        images[0].save(buf, format="PDF", save_all=True, append_images=images[1:])
    return buf.getvalue()
```

---

## 테스트 (TDD — 먼저 작성)

### `tests/unit/test_fax_converter.py`
```python
import io
import pytest
from unittest.mock import patch, MagicMock
from avantfax.fax_view.converter import tiff_page_to_png, get_page_count

class TestGetPageCount:
    def test_returns_page_count(self, tmp_path):
        """실제 단일 페이지 TIFF 생성 후 테스트"""
        from PIL import Image
        tiff_file = tmp_path / "test.tif"
        img = Image.new("RGB", (100, 100), color="white")
        img.save(str(tiff_file))
        assert get_page_count(str(tiff_file)) == 1

    def test_returns_zero_for_missing_file(self):
        assert get_page_count("/nonexistent/path.tif") == 0

class TestTiffPageToPng:
    def test_converts_page_to_png(self, tmp_path):
        from PIL import Image
        tiff_file = tmp_path / "test.tif"
        img = Image.new("RGB", (100, 100), color="white")
        img.save(str(tiff_file))

        result = tiff_page_to_png(str(tiff_file), 0)
        assert isinstance(result, bytes)
        # PNG 시그니처 확인
        assert result[:8] == b"\x89PNG\r\n\x1a\n"

    def test_rotate_90_changes_dimensions(self, tmp_path):
        from PIL import Image
        tiff_file = tmp_path / "wide.tif"
        img = Image.new("RGB", (200, 100), color="white")  # 가로 200, 세로 100
        img.save(str(tiff_file))

        normal = tiff_page_to_png(str(tiff_file), 0, rotate=0)
        rotated = tiff_page_to_png(str(tiff_file), 0, rotate=90)

        normal_img = Image.open(io.BytesIO(normal))
        rotated_img = Image.open(io.BytesIO(rotated))
        # 회전 후 가로/세로 뒤바뀜
        assert normal_img.size == (200, 100)
        assert rotated_img.size == (100, 200)

    def test_raises_on_invalid_page(self, tmp_path):
        from PIL import Image
        tiff_file = tmp_path / "single.tif"
        img = Image.new("RGB", (100, 100))
        img.save(str(tiff_file))

        with pytest.raises(EOFError):
            tiff_page_to_png(str(tiff_file), 99)  # 존재하지 않는 페이지
```

### `tests/unit/test_fax_view_routes.py`
```python
class TestFaxViewRoutes:
    def test_view_redirects_when_not_logged_in(self, client):
        resp = client.get("/fax/1/view")
        assert resp.status_code == 302

    def test_view_404_on_missing_fax(self, auth_client):
        resp = auth_client.get("/fax/99999/view")
        assert resp.status_code == 404

    def test_view_fax(self, auth_client, inbox_fax, mock_tiff):
        with mock_tiff(inbox_fax.fax_path, page_count=3):
            resp = auth_client.get(f"/fax/{inbox_fax.id}/view")
            assert resp.status_code == 200

    def test_page_image_returns_png(self, auth_client, inbox_fax, mock_tiff):
        with mock_tiff(inbox_fax.fax_path):
            resp = auth_client.get(f"/fax/{inbox_fax.id}/page/0")
            assert resp.status_code == 200
            assert resp.content_type == "image/png"

    def test_rotate_returns_json(self, auth_client, inbox_fax, mock_tiff):
        with mock_tiff(inbox_fax.fax_path):
            resp = auth_client.post(f"/fax/{inbox_fax.id}/rotate/0")
            assert resp.status_code == 200
            data = resp.get_json()
            assert data["rotation"] == 90

    def test_refax_requires_orig_fax_num(self, auth_client, db_session, sample_user):
        from avantfax.models.fax import Fax
        fax = Fax(fax_path="/x.tif", is_inbox=True, user_id=sample_user.id, orig_fax_num=None)
        db_session.add(fax); db_session.commit()
        resp = auth_client.post(f"/fax/{fax.id}/refax")
        assert resp.status_code == 400
```

### `tests/conftest.py` 추가 fixture
```python
@pytest.fixture
def mock_tiff():
    """TIFF 파일 존재 여부 및 변환 결과를 mock"""
    from contextlib import contextmanager
    from unittest.mock import patch
    from PIL import Image
    import io

    @contextmanager
    def _mock(path: str, page_count: int = 1):
        png_buf = io.BytesIO()
        Image.new("RGB", (100, 100), "white").save(png_buf, format="PNG")
        png_bytes = png_buf.getvalue()

        with patch("avantfax.fax_view.converter.get_page_count", return_value=page_count), \
             patch("avantfax.fax_view.converter.tiff_page_to_png", return_value=png_bytes):
            yield

    return _mock
```

---

## 완료 기준
- [ ] TIFF → PNG 변환 정상 동작 (실제 TIFF 파일 사용)
- [ ] 멀티페이지 TIFF 각 페이지 개별 조회
- [ ] 90° 회전 반영된 이미지 반환
- [ ] PDF 다운로드 정상 동작
- [ ] 재전송 시 HylaFAX 호출 (Phase 6에서 연동)
- [ ] 존재하지 않는 팩스 404 응답
- [ ] 모든 테스트 통과 + 커버리지 90% 이상
