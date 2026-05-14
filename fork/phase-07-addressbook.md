# Phase 7 — 주소록 / 배포 목록 (Address Book & Distribution Lists)

## 목표
회사 주소록(팩스·이메일 연락처), 개인 배포 목록을 CRUD한다.
CSV 가져오기/내보내기와 팩스 전송 자동완성 연동도 포함한다.

---

## 생성할 파일 목록

```
src/avantfax/
├── addressbook/
│   ├── __init__.py
│   ├── routes.py
│   ├── forms.py
│   └── csv_io.py        # CSV 가져오기/내보내기
└── templates/
    └── addressbook/
        ├── index.html
        ├── edit.html
        ├── email_index.html
        └── email_edit.html

tests/unit/
├── test_addressbook_routes.py
├── test_addressbook_csv.py
└── test_distrolist_routes.py
```

---

## URL 구조

### 팩스 주소록
| Method | URL | 설명 |
|--------|-----|------|
| GET | `/addressbook/` | 목록 |
| GET | `/addressbook/new` | 추가 폼 |
| POST | `/addressbook/new` | 추가 처리 |
| GET | `/addressbook/<id>/edit` | 수정 폼 |
| POST | `/addressbook/<id>/edit` | 수정 처리 |
| POST | `/addressbook/<id>/delete` | 삭제 |
| GET | `/addressbook/export.csv` | CSV 내보내기 |
| POST | `/addressbook/import` | CSV 가져오기 |

### 이메일 주소록
| Method | URL | 설명 |
|--------|-----|------|
| GET | `/emailbook/` | 목록 |
| GET | `/emailbook/new` | 추가 폼 |
| POST | `/emailbook/new` | 추가 처리 |
| GET | `/emailbook/<id>/edit` | 수정 폼 |
| POST | `/emailbook/<id>/edit` | 수정 처리 |
| POST | `/emailbook/<id>/delete` | 삭제 |

### 배포 목록
| Method | URL | 설명 |
|--------|-----|------|
| GET | `/distrolist/` | 목록 |
| GET | `/distrolist/new` | 추가 폼 |
| POST | `/distrolist/new` | 추가 처리 |
| GET | `/distrolist/<id>/edit` | 수정 폼 |
| POST | `/distrolist/<id>/edit` | 수정 처리 |
| POST | `/distrolist/<id>/delete` | 삭제 |

---

## 구현 상세

### `src/avantfax/addressbook/forms.py`
```python
from flask_wtf import FlaskForm
from wtforms import StringField, IntegerField, SelectField
from wtforms.validators import DataRequired, Email, Optional, Length

class AddressBookForm(FlaskForm):
    company = StringField("Company", validators=[DataRequired(), Length(max=255)])

class AddressBookFaxForm(FlaskForm):
    address_book_id = SelectField("Company", coerce=int, validators=[DataRequired()])
    fax_number = StringField("Fax Number", validators=[DataRequired(), Length(max=20)])
    email = StringField("Email", validators=[Optional(), Email(), Length(max=100)])
    description = StringField("Description", validators=[Optional(), Length(max=30)])
    to_person = StringField("Contact Person", validators=[Optional(), Length(max=150)])
    to_location = StringField("Location", validators=[Optional(), Length(max=150)])
    to_voicenumber = StringField("Voice Number", validators=[Optional(), Length(max=150)])

class AddressBookEmailForm(FlaskForm):
    address_book_id = SelectField("Company", coerce=int, validators=[DataRequired()])
    contact_name = StringField("Name", validators=[Optional(), Length(max=255)])
    contact_email = StringField("Email", validators=[DataRequired(), Email(), Length(max=255)])

class DistributionListForm(FlaskForm):
    list_name = StringField("List Name", validators=[DataRequired(), Length(max=255)])
    # list_data는 선택된 연락처 ID JSON으로 처리
```

### `src/avantfax/addressbook/csv_io.py`
```python
"""
CSV 가져오기/내보내기.
컬럼: company, fax_number, to_person, email, description, to_location, to_voicenumber
"""
import csv
import io
from avantfax.extensions import db
from avantfax.models.address_book import AddressBook, AddressBookFax

EXPORT_FIELDS = [
    "company", "fax_number", "to_person", "email",
    "description", "to_location", "to_voicenumber"
]

def export_csv() -> str:
    """모든 팩스 연락처를 CSV 문자열로 반환"""
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=EXPORT_FIELDS)
    writer.writeheader()

    contacts = db.session.scalars(
        db.select(AddressBookFax).join(AddressBook)
    ).all()
    for c in contacts:
        writer.writerow({
            "company": c.address_book.company if c.address_book else "",
            "fax_number": c.fax_number,
            "to_person": c.to_person or "",
            "email": c.email or "",
            "description": c.description or "",
            "to_location": c.to_location or "",
            "to_voicenumber": c.to_voicenumber or "",
        })
    return buf.getvalue()

class ImportResult:
    def __init__(self):
        self.imported = 0
        self.skipped = 0
        self.errors: list[str] = []

def import_csv(content: str) -> ImportResult:
    """CSV 문자열을 파싱하여 DB에 삽입. 결과 반환."""
    result = ImportResult()
    reader = csv.DictReader(io.StringIO(content))

    for i, row in enumerate(reader, start=2):
        fax_number = (row.get("fax_number") or "").strip()
        company = (row.get("company") or "").strip()

        if not fax_number:
            result.errors.append(f"Row {i}: missing fax_number")
            result.skipped += 1
            continue

        # 회사 찾기 또는 생성
        ab = None
        if company:
            ab = db.session.scalars(
                db.select(AddressBook).where(AddressBook.company == company)
            ).first()
            if not ab:
                ab = AddressBook(company=company)
                db.session.add(ab)
                db.session.flush()

        contact = AddressBookFax(
            address_book_id=ab.id if ab else None,
            fax_number=fax_number,
            to_person=row.get("to_person", ""),
            email=row.get("email", ""),
            description=row.get("description", ""),
            to_location=row.get("to_location", ""),
            to_voicenumber=row.get("to_voicenumber", ""),
        )
        db.session.add(contact)
        result.imported += 1

    db.session.commit()
    return result
```

### `src/avantfax/addressbook/routes.py` (핵심 부분)
```python
@addressbook_bp.get("/export.csv")
@login_required
def export_csv():
    from .csv_io import export_csv as do_export
    from flask import Response
    content = do_export()
    return Response(
        content,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=addressbook.csv"}
    )

@addressbook_bp.post("/import")
@login_required
def import_csv():
    file = request.files.get("csv_file")
    if not file:
        flash("No file selected.", "error")
        return redirect(url_for("addressbook.index"))
    content = file.read().decode("utf-8-sig")  # BOM 처리
    from .csv_io import import_csv as do_import
    result = do_import(content)
    flash(f"Imported {result.imported} contacts. Skipped {result.skipped}.", "success")
    if result.errors:
        flash(f"Errors: {'; '.join(result.errors[:5])}", "warning")
    return redirect(url_for("addressbook.index"))
```

---

## 테스트 (TDD — 먼저 작성)

### `tests/unit/test_addressbook_csv.py`
```python
import pytest
from avantfax.addressbook.csv_io import import_csv, export_csv, ImportResult

class TestImportCsv:
    def test_import_single_row(self, app, db_session):
        with app.app_context():
            csv_content = "company,fax_number,to_person,email,description,to_location,to_voicenumber\n"
            csv_content += "Acme Corp,+821012345678,John Doe,john@acme.com,Main fax,,\n"
            result = import_csv(csv_content)
            assert result.imported == 1
            assert result.skipped == 0
            assert not result.errors

    def test_skips_row_without_fax_number(self, app, db_session):
        with app.app_context():
            csv_content = "company,fax_number,to_person\nAcme,,John\n"
            result = import_csv(csv_content)
            assert result.imported == 0
            assert result.skipped == 1
            assert any("missing fax_number" in e for e in result.errors)

    def test_creates_address_book_for_new_company(self, app, db_session):
        with app.app_context():
            from avantfax.models.address_book import AddressBook
            from avantfax.extensions import db
            csv_content = "company,fax_number\nNewCo,+821099999999\n"
            import_csv(csv_content)
            ab = db_session.scalars(
                db.select(AddressBook).where(AddressBook.company == "NewCo")
            ).first()
            assert ab is not None

    def test_import_multiple_rows(self, app, db_session):
        with app.app_context():
            rows = "\n".join([
                "company,fax_number",
                "Corp A,+1111",
                "Corp B,+2222",
                "Corp C,+3333",
            ])
            result = import_csv(rows)
            assert result.imported == 3

class TestExportCsv:
    def test_export_returns_csv_string(self, app, db_session):
        with app.app_context():
            from avantfax.models.address_book import AddressBook, AddressBookFax
            ab = AddressBook(company="TestCo")
            db_session.add(ab); db_session.flush()
            fax = AddressBookFax(address_book_id=ab.id, fax_number="+821011112222")
            db_session.add(fax); db_session.commit()
            content = export_csv()
            assert "TestCo" in content
            assert "+821011112222" in content

    def test_export_has_header_row(self, app, db_session):
        with app.app_context():
            content = export_csv()
            assert "fax_number" in content
            assert "company" in content
```

### `tests/unit/test_addressbook_routes.py`
```python
class TestAddressBookCRUD:
    def test_list_requires_login(self, client):
        assert client.get("/addressbook/").status_code == 302

    def test_list_returns_200(self, auth_client):
        assert auth_client.get("/addressbook/").status_code == 200

    def test_create_fax_contact(self, auth_client, db_session):
        from avantfax.models.address_book import AddressBook, AddressBookFax
        from avantfax.extensions import db
        ab = AddressBook(company="TestCo"); db_session.add(ab); db_session.commit()
        resp = auth_client.post("/addressbook/new", data={
            "address_book_id": ab.id,
            "fax_number": "+821099887766",
            "to_person": "Jane Smith",
        }, follow_redirects=False)
        assert resp.status_code == 302
        contact = db_session.scalars(
            db.select(AddressBookFax).where(AddressBookFax.fax_number == "+821099887766")
        ).first()
        assert contact is not None

    def test_edit_fax_contact(self, auth_client, db_session, sample_fax_contact):
        resp = auth_client.post(f"/addressbook/{sample_fax_contact.id}/edit", data={
            "address_book_id": sample_fax_contact.address_book_id,
            "fax_number": "+821000000000",
            "to_person": "Updated Name",
        }, follow_redirects=False)
        assert resp.status_code == 302
        db_session.refresh(sample_fax_contact)
        assert sample_fax_contact.fax_number == "+821000000000"

    def test_delete_fax_contact(self, auth_client, db_session, sample_fax_contact):
        fax_id = sample_fax_contact.id
        auth_client.post(f"/addressbook/{fax_id}/delete")
        from avantfax.models.address_book import AddressBookFax
        from avantfax.extensions import db
        assert db_session.get(AddressBookFax, fax_id) is None

    def test_export_csv_returns_csv(self, auth_client, db_session):
        resp = auth_client.get("/addressbook/export.csv")
        assert resp.status_code == 200
        assert resp.content_type == "text/csv; charset=utf-8"
```

### `tests/conftest.py` 추가 fixture
```python
@pytest.fixture
def sample_fax_contact(db_session):
    from avantfax.models.address_book import AddressBook, AddressBookFax
    ab = AddressBook(company="SampleCo")
    db_session.add(ab); db_session.flush()
    contact = AddressBookFax(address_book_id=ab.id, fax_number="+821055556666")
    db_session.add(contact); db_session.commit()
    return contact
```

---

## 완료 기준
- [ ] 팩스 주소록 CRUD 정상 동작
- [ ] 이메일 주소록 CRUD 정상 동작
- [ ] CSV 내보내기 → 파일 다운로드 확인
- [ ] CSV 가져오기 → DB 반영, 오류 행 스킵 및 보고
- [ ] 배포 목록 CRUD (항목 추가/제거 포함)
- [ ] Phase 6 팩스 전송 폼의 주소록 자동완성 연동
- [ ] 모든 테스트 통과 + 커버리지 90% 이상
