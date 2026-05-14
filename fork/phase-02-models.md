# Phase 2 — 데이터베이스 모델

## 목표
원본 MySQL 스키마를 PostgreSQL 기반 SQLAlchemy 2.x 모델로 전환한다.
Alembic 마이그레이션으로 스키마를 관리하며, 각 모델은 테스트 먼저 작성한다.

---

## 작성 순서 (의존성 순)

```
FaxCategory → CoverPage → Modem → DIDRoute → BarcodeRoute
→ AddressBook → AddressBookFax → AddressBookEmail
→ User → UserPassword
→ Fax
→ DistributionList → DynConf → SysLog
```

---

## 생성할 파일 목록

```
src/avantfax/models/
├── __init__.py          # 모든 모델 재export
├── category.py          # FaxCategory
├── cover.py             # CoverPage
├── modem.py             # Modem
├── routing.py           # DIDRoute, BarcodeRoute
├── address_book.py      # AddressBook, AddressBookFax, AddressBookEmail
├── user.py              # User, UserPassword
├── fax.py               # Fax (inbox + outbox + archive 통합)
├── distribution_list.py # DistributionList
├── dynconf.py           # DynConf
└── syslog.py            # SysLog

tests/unit/
├── test_model_category.py
├── test_model_cover.py
├── test_model_modem.py
├── test_model_routing.py
├── test_model_address_book.py
├── test_model_user.py
├── test_model_fax.py
├── test_model_distribution_list.py
└── test_model_misc.py
```

---

## 모델 구현 상세

### `src/avantfax/models/category.py`
```python
from avantfax.extensions import db
from sqlalchemy.orm import Mapped, mapped_column

class FaxCategory(db.Model):
    __tablename__ = "fax_category"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(db.String(30), nullable=False)

    def __repr__(self) -> str:
        return f"<FaxCategory {self.name!r}>"
```

### `src/avantfax/models/cover.py`
```python
class CoverPage(db.Model):
    __tablename__ = "cover_page"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(db.String(64), nullable=False)
    file: Mapped[str] = mapped_column(db.String(255), nullable=False)
```

### `src/avantfax/models/modem.py`
```python
class Modem(db.Model):
    __tablename__ = "modem"

    id: Mapped[int] = mapped_column(primary_key=True)
    device: Mapped[str] = mapped_column(db.String(10), nullable=False, unique=True)
    alias: Mapped[str | None] = mapped_column(db.String(40))
    contact: Mapped[str | None] = mapped_column(db.String(100))  # 알림 이메일
    printer: Mapped[str | None] = mapped_column(db.String(100))
    category_id: Mapped[int | None] = mapped_column(db.ForeignKey("fax_category.id"))

    category: Mapped["FaxCategory | None"] = relationship(back_populates=None)
```

### `src/avantfax/models/routing.py`
```python
class DIDRoute(db.Model):
    __tablename__ = "did_route"

    id: Mapped[int] = mapped_column(primary_key=True)
    route_code: Mapped[str] = mapped_column(db.String(10), nullable=False)
    alias: Mapped[str | None] = mapped_column(db.String(40))
    contact: Mapped[str | None] = mapped_column(db.String(100))
    printer: Mapped[str | None] = mapped_column(db.String(100))
    category_id: Mapped[int | None] = mapped_column(db.ForeignKey("fax_category.id"))

class BarcodeRoute(db.Model):
    __tablename__ = "barcode_route"

    id: Mapped[int] = mapped_column(primary_key=True)
    barcode: Mapped[str] = mapped_column(db.Text, nullable=False)
    alias: Mapped[str | None] = mapped_column(db.String(40))
    contact: Mapped[str | None] = mapped_column(db.String(100))
    printer: Mapped[str | None] = mapped_column(db.String(100))
    category_id: Mapped[int | None] = mapped_column(db.ForeignKey("fax_category.id"))
```

### `src/avantfax/models/address_book.py`
```python
class AddressBook(db.Model):
    __tablename__ = "address_book"

    id: Mapped[int] = mapped_column(primary_key=True)
    company: Mapped[str] = mapped_column(db.String(255), nullable=False)

    fax_contacts: Mapped[list["AddressBookFax"]] = relationship(
        back_populates="address_book", cascade="all, delete-orphan"
    )
    email_contacts: Mapped[list["AddressBookEmail"]] = relationship(
        back_populates="address_book", cascade="all, delete-orphan"
    )

class AddressBookFax(db.Model):
    __tablename__ = "address_book_fax"

    id: Mapped[int] = mapped_column(primary_key=True)
    address_book_id: Mapped[int] = mapped_column(db.ForeignKey("address_book.id"))
    fax_number: Mapped[str] = mapped_column(db.String(20), nullable=False)
    email: Mapped[str | None] = mapped_column(db.String(100))
    description: Mapped[str | None] = mapped_column(db.String(30))
    to_person: Mapped[str | None] = mapped_column(db.String(150))
    to_location: Mapped[str | None] = mapped_column(db.String(150))
    to_voicenumber: Mapped[str | None] = mapped_column(db.String(150))
    category_id: Mapped[int | None] = mapped_column(db.ForeignKey("fax_category.id"))
    fax_from: Mapped[int] = mapped_column(default=0)
    fax_to: Mapped[int] = mapped_column(default=0)
    printer: Mapped[str | None] = mapped_column(db.String(100))

    address_book: Mapped["AddressBook"] = relationship(back_populates="fax_contacts")

class AddressBookEmail(db.Model):
    __tablename__ = "address_book_email"

    id: Mapped[int] = mapped_column(primary_key=True)
    address_book_id: Mapped[int] = mapped_column(db.ForeignKey("address_book.id"))
    contact_name: Mapped[str | None] = mapped_column(db.String(255))
    contact_email: Mapped[str] = mapped_column(db.String(255), nullable=False)

    address_book: Mapped["AddressBook"] = relationship(back_populates="email_contacts")
```

### `src/avantfax/models/user.py`
```python
import bcrypt
from datetime import date, datetime
from avantfax.extensions import db
from sqlalchemy.orm import Mapped, mapped_column, relationship

class User(db.Model):
    __tablename__ = "user"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str | None] = mapped_column(db.String(40))
    username: Mapped[str] = mapped_column(db.String(40), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(db.String(255), nullable=False)
    email: Mapped[str] = mapped_column(db.String(99), nullable=False)
    email_sig: Mapped[str | None] = mapped_column(db.Text)
    user_tsi: Mapped[str | None] = mapped_column(db.String(100))
    from_company: Mapped[str | None] = mapped_column(db.String(150))
    from_location: Mapped[str | None] = mapped_column(db.String(150))
    from_voicenumber: Mapped[str | None] = mapped_column(db.String(150))
    from_faxnumber: Mapped[str | None] = mapped_column(db.String(150))
    coverpage_id: Mapped[int | None] = mapped_column(db.ForeignKey("cover_page.id"))
    fax_per_page_inbox: Mapped[int | None] = mapped_column(default=10)
    fax_per_page_archive: Mapped[int | None] = mapped_column(default=10)
    is_superuser: Mapped[bool] = mapped_column(default=False)
    can_delete: Mapped[bool] = mapped_column(default=False)
    is_admin: Mapped[bool] = mapped_column(default=False)
    language: Mapped[str] = mapped_column(db.String(5), default="en")
    modem_devs: Mapped[str | None] = mapped_column(db.Text)   # JSON 직렬화
    did_routing: Mapped[str | None] = mapped_column(db.Text)  # JSON 직렬화
    fax_cats: Mapped[str | None] = mapped_column(db.Text)     # JSON 직렬화
    pwd_expire: Mapped[date | None] = mapped_column(db.Date)
    pwd_cycle: Mapped[int] = mapped_column(default=0)
    pwd_reuse: Mapped[bool] = mapped_column(default=False)
    was_reset: Mapped[bool] = mapped_column(default=False)
    acc_enabled: Mapped[bool] = mapped_column(default=True)
    deleted: Mapped[bool] = mapped_column(default=False)
    any_modem: Mapped[bool] = mapped_column(default=False)
    last_login: Mapped[datetime | None] = mapped_column(db.DateTime)
    last_ip: Mapped[str | None] = mapped_column(db.String(45))  # IPv6 대응

    past_passwords: Mapped[list["UserPassword"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )

    def set_password(self, plain: str) -> None:
        self.password_hash = bcrypt.hashpw(
            plain.encode(), bcrypt.gensalt(rounds=12)
        ).decode()

    def check_password(self, plain: str) -> bool:
        return bcrypt.checkpw(plain.encode(), self.password_hash.encode())

    def is_password_expired(self) -> bool:
        if not self.pwd_expire:
            return False
        return date.today() > self.pwd_expire

class UserPassword(db.Model):
    """비밀번호 재사용 방지용 과거 해시 저장소"""
    __tablename__ = "user_password"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(db.ForeignKey("user.id"), nullable=False)
    pwd_hash: Mapped[str] = mapped_column(db.String(255), nullable=False)

    user: Mapped["User"] = relationship(back_populates="past_passwords")
```

### `src/avantfax/models/fax.py`
```python
class Fax(db.Model):
    """수신(inbox=True) 및 발신(inbox=False) 팩스 통합 모델"""
    __tablename__ = "fax"

    id: Mapped[int] = mapped_column(primary_key=True)
    fax_number_id: Mapped[int | None] = mapped_column()
    company_id: Mapped[int | None] = mapped_column(db.ForeignKey("address_book.id"))
    fax_path: Mapped[str] = mapped_column(db.String(255), nullable=False)
    pages: Mapped[int | None] = mapped_column()
    category_id: Mapped[int | None] = mapped_column(db.ForeignKey("fax_category.id"))
    did_route_id: Mapped[int | None] = mapped_column(db.ForeignKey("did_route.id"))
    description: Mapped[str | None] = mapped_column(db.Text)
    last_operation: Mapped[datetime | None] = mapped_column(db.DateTime)
    last_mod_user_id: Mapped[int | None] = mapped_column(db.ForeignKey("user.id"))
    last_mod_date: Mapped[datetime | None] = mapped_column(db.DateTime)
    arch_stamp: Mapped[datetime | None] = mapped_column(db.DateTime)
    modem_dev: Mapped[str | None] = mapped_column(db.String(10))
    user_id: Mapped[int | None] = mapped_column(db.ForeignKey("user.id"))
    orig_fax_num: Mapped[str | None] = mapped_column(db.String(20))
    fax_content: Mapped[str | None] = mapped_column(db.Text)  # OCR 텍스트
    is_inbox: Mapped[bool] = mapped_column(default=True)
    is_archived: Mapped[bool] = mapped_column(default=False)

    user: Mapped["User | None"] = relationship(foreign_keys=[user_id])
    last_mod_user: Mapped["User | None"] = relationship(foreign_keys=[last_mod_user_id])
    category: Mapped["FaxCategory | None"] = relationship()
    did_route: Mapped["DIDRoute | None"] = relationship()
```

### `src/avantfax/models/distribution_list.py`
```python
class DistributionList(db.Model):
    __tablename__ = "distribution_list"

    id: Mapped[int] = mapped_column(primary_key=True)
    list_name: Mapped[str] = mapped_column(db.String(255), nullable=False)
    list_data: Mapped[str | None] = mapped_column(db.Text)  # JSON: 연락처 ID 목록
    last_mod_date: Mapped[datetime | None] = mapped_column(db.DateTime)
    last_mod_user_id: Mapped[int | None] = mapped_column(db.ForeignKey("user.id"))
```

### `src/avantfax/models/dynconf.py`
```python
class DynConf(db.Model):
    """블랙리스트 등 동적 설정"""
    __tablename__ = "dyn_conf"

    id: Mapped[int] = mapped_column(primary_key=True)
    device: Mapped[str | None] = mapped_column(db.String(20))
    call_id: Mapped[str | None] = mapped_column(db.String(100))
```

### `src/avantfax/models/syslog.py`
```python
class SysLog(db.Model):
    __tablename__ = "sys_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    log_date: Mapped[datetime] = mapped_column(db.DateTime, default=datetime.utcnow)
    log_text: Mapped[str] = mapped_column(db.Text, nullable=False)
```

---

## 테스트 (TDD — 먼저 작성)

### `tests/unit/test_model_user.py`
```python
import pytest
from avantfax.models.user import User, UserPassword

class TestUser:
    def test_set_password_stores_hash(self, db_session):
        user = User(username="alice", email="alice@example.com")
        user.set_password("secret123")
        assert user.password_hash != "secret123"
        assert user.password_hash.startswith("$2b$")

    def test_check_password_correct(self, db_session):
        user = User(username="bob", email="bob@example.com")
        user.set_password("mypassword")
        assert user.check_password("mypassword") is True

    def test_check_password_wrong(self, db_session):
        user = User(username="carol", email="carol@example.com")
        user.set_password("correct")
        assert user.check_password("wrong") is False

    def test_password_expired_when_past_date(self, db_session):
        from datetime import date, timedelta
        user = User(username="dave", email="dave@example.com")
        user.pwd_expire = date.today() - timedelta(days=1)
        assert user.is_password_expired() is True

    def test_password_not_expired_when_future(self, db_session):
        from datetime import date, timedelta
        user = User(username="eve", email="eve@example.com")
        user.pwd_expire = date.today() + timedelta(days=30)
        assert user.is_password_expired() is False

    def test_password_not_expired_when_no_expiry(self, db_session):
        user = User(username="frank", email="frank@example.com")
        assert user.is_password_expired() is False

    def test_username_unique_constraint(self, db_session):
        u1 = User(username="same", email="a@example.com")
        u2 = User(username="same", email="b@example.com")
        u1.set_password("pass"); u2.set_password("pass")
        db_session.add(u1); db_session.commit()
        db_session.add(u2)
        with pytest.raises(Exception):  # IntegrityError
            db_session.commit()

class TestUserPassword:
    def test_past_password_stored(self, db_session):
        user = User(username="hist", email="hist@example.com")
        user.set_password("current")
        db_session.add(user); db_session.commit()

        past = UserPassword(user_id=user.id, pwd_hash="oldhash")
        db_session.add(past); db_session.commit()

        assert len(user.past_passwords) == 1
```

### `tests/unit/test_model_fax.py`
```python
class TestFax:
    def test_fax_defaults_to_inbox(self, db_session, sample_user):
        from avantfax.models.fax import Fax
        fax = Fax(fax_path="/hylafax/recvd/fax001.tif", user_id=sample_user.id)
        db_session.add(fax); db_session.commit()
        assert fax.is_inbox is True
        assert fax.is_archived is False

    def test_outbound_fax_flag(self, db_session, sample_user):
        from avantfax.models.fax import Fax
        fax = Fax(fax_path="/hylafax/sent/fax002.tif", is_inbox=False, user_id=sample_user.id)
        db_session.add(fax); db_session.commit()
        assert fax.is_inbox is False
```

### `tests/conftest.py` 추가 fixture
```python
@pytest.fixture
def db_session(app):
    with app.app_context():
        from avantfax.extensions import db
        yield db.session
        db.session.rollback()

@pytest.fixture
def sample_user(db_session):
    from avantfax.models.user import User
    user = User(username="testuser", email="test@example.com")
    user.set_password("testpass123")
    db_session.add(user)
    db_session.commit()
    return user
```

---

## Alembic 마이그레이션 절차

각 모델 파일 작성 후:
```bash
# 모든 모델을 models/__init__.py에서 import한 뒤
uv run alembic revision --autogenerate -m "add all initial tables"
uv run alembic upgrade head

# 테스트 DB도 적용
DATABASE_URL=$TEST_DATABASE_URL uv run alembic upgrade head
```

---

## 완료 기준
- [ ] 모든 모델 파일 생성 및 SQLAlchemy 오류 없음
- [ ] `uv run alembic upgrade head` 성공
- [ ] 모든 모델 단위 테스트 통과
- [ ] 커버리지 90% 이상 유지
