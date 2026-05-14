# Phase 1 — 프로젝트 부트스트랩

## 목표
빌드·테스트 파이프라인을 완성하고, 빈 Flask 앱이 정상 기동되는 상태를 만든다.
이후 모든 Phase는 이 골격 위에 쌓인다.

---

## 산출물 체크리스트

### 1-1. uv 프로젝트 초기화
```bash
cd fork
uv init --package
uv python pin 3.14
```
생성되는 파일:
- `pyproject.toml`
- `src/avantfax/__init__.py`
- `.python-version` (내용: `3.14`)

### 1-2. 의존성 추가
```bash
# 런타임
uv add flask sqlalchemy alembic "psycopg[binary]" bcrypt flask-wtf python-dotenv pillow

# 개발
uv add --dev pytest pytest-cov pytest-flask factory-boy
```

### 1-3. pyproject.toml 설정 추가
`[tool.pytest.ini_options]` 및 `[tool.coverage.*]` 섹션 추가:
```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "--cov=src/avantfax --cov-report=term-missing --cov-fail-under=90"

[tool.coverage.run]
source = ["src/avantfax"]
omit = ["*/alembic/*"]

[tool.coverage.report]
exclude_lines = [
    "pragma: no cover",
    "if TYPE_CHECKING:",
    "raise NotImplementedError",
]
```

### 1-4. 생성할 파일 목록
```
fork/
├── pyproject.toml
├── .python-version
├── .env
├── .env.example
├── .gitignore
├── COPYING.txt                        # GPL v2 전문 복사
├── alembic.ini
├── alembic/
│   ├── env.py
│   └── versions/
│       └── .gitkeep
├── src/
│   └── avantfax/
│       ├── __init__.py
│       ├── app.py                     # create_app()
│       ├── config.py                  # Config 클래스 3종
│       └── extensions.py              # db = SQLAlchemy()
└── tests/
    ├── __init__.py
    └── conftest.py
```

---

## 구현 상세

### `src/avantfax/config.py`
```python
import os
from dataclasses import dataclass, field

class Config:
    SECRET_KEY: str = os.environ.get("SECRET_KEY", "dev-secret-key")
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False
    WTF_CSRF_ENABLED: bool = True
    BCRYPT_WORK_FACTOR: int = 12
    SESSION_LIFETIME_HOURS: int = 8
    MAX_LOGIN_ATTEMPTS: int = 5

class DevelopmentConfig(Config):
    DEBUG: bool = True
    SQLALCHEMY_DATABASE_URI: str = os.environ.get(
        "DATABASE_URL",
        "postgresql+psycopg://avantfax:avantfax_dev@localhost:5432/avantfax"
    )

class TestingConfig(Config):
    TESTING: bool = True
    WTF_CSRF_ENABLED: bool = False          # 테스트에서 CSRF 비활성화
    SQLALCHEMY_DATABASE_URI: str = os.environ.get(
        "TEST_DATABASE_URL",
        "postgresql+psycopg://avantfax:avantfax_test@localhost:5433/avantfax_test"
    )

class ProductionConfig(Config):
    DEBUG: bool = False
    WTF_CSRF_ENABLED: bool = True
    SQLALCHEMY_DATABASE_URI: str = os.environ["DATABASE_URL"]  # 미설정 시 즉시 실패

config_map = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
```

### `src/avantfax/extensions.py`
```python
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()
csrf = CSRFProtect()
```

### `src/avantfax/app.py`
```python
from flask import Flask
from .config import config_map
from .extensions import db, csrf

def create_app(config_name: str = "development") -> Flask:
    app = Flask(__name__, instance_relative_config=False)
    app.config.from_object(config_map[config_name])

    db.init_app(app)
    csrf.init_app(app)

    # Blueprint 등록 (이후 Phase에서 추가)
    # from .auth import auth_bp
    # app.register_blueprint(auth_bp)

    @app.get("/healthz")
    def health():
        return {"status": "ok"}

    return app
```

### `tests/conftest.py`
```python
import pytest
from avantfax.app import create_app
from avantfax.extensions import db as _db

@pytest.fixture(scope="session")
def app():
    app = create_app("testing")
    with app.app_context():
        _db.create_all()
        yield app
        _db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()
```

### `.env.example`
```dotenv
FLASK_ENV=development
SECRET_KEY=change-me
DATABASE_URL=postgresql+psycopg://avantfax:avantfax_dev@localhost:5432/avantfax
TEST_DATABASE_URL=postgresql+psycopg://avantfax:avantfax_test@localhost:5433/avantfax_test

MAIL_SERVER=localhost
MAIL_PORT=25
MAIL_FROM=avantfax@localhost

HYLAFAX_HOST=localhost
HYLAFAX_PORT=4559
```

### `scripts/podman_db_start.sh`
```bash
#!/usr/bin/env bash
set -euo pipefail

# 개발 DB
podman run -d \
  --name avantfax-db \
  -e POSTGRES_DB=avantfax \
  -e POSTGRES_USER=avantfax \
  -e POSTGRES_PASSWORD=avantfax_dev \
  -p 5432:5432 \
  postgres:17-alpine

# 테스트 DB
podman run -d \
  --name avantfax-test-db \
  -e POSTGRES_DB=avantfax_test \
  -e POSTGRES_USER=avantfax \
  -e POSTGRES_PASSWORD=avantfax_test \
  -p 5433:5432 \
  postgres:17-alpine

echo "DB containers started."
```

### `scripts/podman_db_stop.sh`
```bash
#!/usr/bin/env bash
podman stop avantfax-db avantfax-test-db
podman rm avantfax-db avantfax-test-db
```

### `alembic/env.py` 핵심 설정
```python
from avantfax.app import create_app
from avantfax.extensions import db

app = create_app("development")
config.set_main_option("sqlalchemy.url", app.config["SQLALCHEMY_DATABASE_URI"])

target_metadata = db.metadata
```

---

## 테스트 (TDD — 먼저 작성)

### `tests/unit/test_app_factory.py`
```python
def test_create_app_development(app):
    assert app.config["DEBUG"] is True
    assert not app.config["TESTING"]

def test_create_app_testing():
    from avantfax.app import create_app
    app = create_app("testing")
    assert app.config["TESTING"] is True
    assert app.config["WTF_CSRF_ENABLED"] is False

def test_create_app_unknown_config_raises():
    from avantfax.app import create_app
    import pytest
    with pytest.raises(KeyError):
        create_app("nonexistent")

def test_health_endpoint(client):
    resp = client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json["status"] == "ok"
```

---

## 완료 기준
- [ ] `uv run pytest` 실행 시 전체 테스트 통과
- [ ] 커버리지 90% 이상
- [ ] `uv run flask --app src/avantfax/app run` 으로 서버 기동 확인
- [ ] `/healthz` 200 응답 확인
- [ ] `scripts/podman_db_start.sh` 실행 후 PostgreSQL 연결 확인
- [ ] `uv run alembic upgrade head` 오류 없이 실행
