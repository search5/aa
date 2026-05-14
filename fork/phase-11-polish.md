# Phase 11 — 설정·마무리 (Settings & Production Readiness)

## 목표
사용자 설정 페이지, TailwindCSS 빌드 파이프라인, 에러 페이지, 로깅, 운영 컨테이너 설정을 완성하여 배포 가능한 상태로 마무리한다.

---

## 생성할 파일 목록

```
src/avantfax/
├── settings/
│   ├── __init__.py
│   ├── routes.py
│   └── forms.py
└── templates/
    ├── settings/
    │   └── index.html
    └── errors/
        ├── 404.html
        └── 500.html

fork/
├── tailwind.config.js
├── src/avantfax/static/css/
│   └── input.css             # TailwindCSS 입력 파일
├── podman-compose.yml        # 운영용 컨테이너 설정
└── scripts/
    └── build_css.sh          # TailwindCSS 빌드 스크립트

tests/unit/
└── test_settings_routes.py
```

---

## 구현 상세

### `src/avantfax/settings/forms.py`
```python
from flask_wtf import FlaskForm
from wtforms import StringField, SelectField, IntegerField, TextAreaField, BooleanField
from wtforms.validators import Optional, Email, Length, NumberRange

class UserSettingsForm(FlaskForm):
    name = StringField("Full Name", validators=[Optional(), Length(max=40)])
    email = StringField("Email", validators=[Optional(), Email(), Length(max=99)])
    email_sig = TextAreaField("Email Signature", validators=[Optional()])
    user_tsi = StringField("TSI (Fax ID)", validators=[Optional(), Length(max=100)])
    from_company = StringField("Company", validators=[Optional(), Length(max=150)])
    from_location = StringField("Location", validators=[Optional(), Length(max=150)])
    from_voicenumber = StringField("Voice Number", validators=[Optional(), Length(max=150)])
    from_faxnumber = StringField("Fax Number", validators=[Optional(), Length(max=150)])
    coverpage_id = SelectField("Default Cover Page", coerce=int, choices=[(0, "None")])
    fax_per_page_inbox = IntegerField(
        "Faxes per page (Inbox)",
        validators=[Optional(), NumberRange(min=5, max=100)],
        default=10,
    )
    fax_per_page_archive = IntegerField(
        "Faxes per page (Archive)",
        validators=[Optional(), NumberRange(min=5, max=100)],
        default=10,
    )
    language = SelectField("Language", choices=[
        ("en", "English"), ("ko", "한국어"), ("ja", "日本語"),
        ("de", "Deutsch"), ("fr", "Français"), ("es", "Español"),
        ("zh", "中文"), ("it", "Italiano"),
    ])
```

### `src/avantfax/settings/routes.py`
```python
from flask import render_template, redirect, url_for, flash
from avantfax.extensions import db
from avantfax.models.cover import CoverPage
from avantfax.auth.decorators import login_required
from avantfax.auth.utils import get_current_user
from .forms import UserSettingsForm
from . import settings_bp

@settings_bp.get("/")
@settings_bp.post("/")
@login_required
def index():
    user = get_current_user()
    form = UserSettingsForm(obj=user)
    form.coverpage_id.choices = [(0, "None")] + [
        (c.id, c.title)
        for c in db.session.scalars(db.select(CoverPage))
    ]

    if form.validate_on_submit():
        form.populate_obj(user)
        if form.coverpage_id.data == 0:
            user.coverpage_id = None
        db.session.commit()
        flash("Settings saved.", "success")
        return redirect(url_for("settings.index"))

    return render_template("settings/index.html", form=form, user=user)
```

### `src/avantfax/app.py` — 에러 핸들러 추가
```python
def create_app(config_name: str = "development") -> Flask:
    app = Flask(...)
    ...

    # 에러 핸들러
    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/404.html"), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(500)
    def internal_error(e):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    return app
```

### `src/avantfax/app.py` — 로깅 설정 추가
```python
import logging

def configure_logging(app: Flask) -> None:
    if not app.debug:
        handler = logging.StreamHandler()
        handler.setLevel(logging.INFO)
        formatter = logging.Formatter(
            "%(asctime)s %(levelname)s %(name)s: %(message)s"
        )
        handler.setFormatter(formatter)
        app.logger.addHandler(handler)
        app.logger.setLevel(logging.INFO)
```

### `tailwind.config.js`
```javascript
/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/avantfax/templates/**/*.html",
    "./src/avantfax/static/js/**/*.js",
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          50: "#f0f9ff",
          500: "#0ea5e9",
          600: "#0284c7",
          700: "#0369a1",
        },
      },
    },
  },
  plugins: [],
}
```

### `src/avantfax/static/css/input.css`
```css
@tailwind base;
@tailwind components;
@tailwind utilities;

@layer components {
  .btn-primary {
    @apply bg-primary-600 text-white px-4 py-2 rounded hover:bg-primary-700 transition-colors;
  }
  .btn-danger {
    @apply bg-red-600 text-white px-4 py-2 rounded hover:bg-red-700 transition-colors;
  }
  .form-input {
    @apply border border-gray-300 rounded px-3 py-2 w-full focus:outline-none focus:ring-2 focus:ring-primary-500;
  }
  .table-row {
    @apply border-b border-gray-200 hover:bg-gray-50;
  }
}
```

### `scripts/build_css.sh`
```bash
#!/usr/bin/env bash
# TailwindCSS standalone CLI 사용 (Node.js 불필요)
# 다운로드: https://github.com/tailwindlabs/tailwindcss/releases

set -euo pipefail
TAILWIND_BIN="${TAILWIND_BIN:-./tailwindcss}"

if [ ! -f "$TAILWIND_BIN" ]; then
    echo "Downloading TailwindCSS standalone CLI..."
    curl -sLO "https://github.com/tailwindlabs/tailwindcss/releases/latest/download/tailwindcss-macos-arm64"
    mv tailwindcss-macos-arm64 tailwindcss
    chmod +x tailwindcss
    TAILWIND_BIN="./tailwindcss"
fi

"$TAILWIND_BIN" \
    -i src/avantfax/static/css/input.css \
    -o src/avantfax/static/css/tailwind.min.css \
    --minify

echo "CSS built: src/avantfax/static/css/tailwind.min.css"
```

### `podman-compose.yml` (운영용)
```yaml
version: "3.9"

services:
  db:
    image: postgres:17-alpine
    environment:
      POSTGRES_DB: avantfax
      POSTGRES_USER: avantfax
      POSTGRES_PASSWORD: "${DB_PASSWORD}"
    volumes:
      - avantfax_pgdata:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U avantfax"]
      interval: 10s
      timeout: 5s
      retries: 5

  web:
    build: .
    command: uv run gunicorn -w 4 -b 0.0.0.0:8000 "avantfax.app:create_app('production')"
    environment:
      DATABASE_URL: "postgresql+psycopg://avantfax:${DB_PASSWORD}@db:5432/avantfax"
      SECRET_KEY: "${SECRET_KEY}"
      FLASK_ENV: production
    ports:
      - "8000:8000"
    depends_on:
      db:
        condition: service_healthy
    volumes:
      - avantfax_faxes:/var/spool/hylafax

volumes:
  avantfax_pgdata:
  avantfax_faxes:
```

### `Dockerfile` (운영용)
```dockerfile
FROM python:3.14-slim

WORKDIR /app

# uv 설치
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# 의존성 먼저 복사 (캐시 활용)
COPY pyproject.toml .
RUN uv sync --no-dev

# 소스 복사
COPY src/ src/

# TailwindCSS 빌드된 CSS 복사
COPY src/avantfax/static/css/tailwind.min.css src/avantfax/static/css/

EXPOSE 8000
CMD ["uv", "run", "gunicorn", "-w", "4", "-b", "0.0.0.0:8000", "avantfax.app:create_app('production')"]
```

---

## 환경변수 유효성 검사

`create_app()` 내에서 운영 모드 시작 시 필수 환경변수 확인:
```python
def validate_production_config(app: Flask) -> None:
    if app.config.get("ENV") != "production":
        return
    required = ["SECRET_KEY", "DATABASE_URL"]
    missing = [k for k in required if not app.config.get(k)]
    if missing:
        raise RuntimeError(f"Missing required config: {', '.join(missing)}")
    if app.config["SECRET_KEY"] == "dev-secret-key":
        raise RuntimeError("SECRET_KEY must be changed in production!")
```

---

## 테스트 (TDD — 먼저 작성)

### `tests/unit/test_settings_routes.py`
```python
class TestSettingsRoutes:
    def test_settings_requires_login(self, client):
        assert client.get("/settings/").status_code == 302

    def test_settings_get(self, auth_client):
        assert auth_client.get("/settings/").status_code == 200

    def test_settings_save(self, auth_client, db_session, sample_user):
        resp = auth_client.post("/settings/", data={
            "name": "Updated Name",
            "email": "updated@example.com",
            "language": "ko",
            "fax_per_page_inbox": 20,
            "fax_per_page_archive": 15,
            "coverpage_id": 0,
        }, follow_redirects=False)
        assert resp.status_code == 302
        db_session.refresh(sample_user)
        assert sample_user.name == "Updated Name"
        assert sample_user.language == "ko"
        assert sample_user.fax_per_page_inbox == 20

    def test_settings_invalid_per_page(self, auth_client):
        resp = auth_client.post("/settings/", data={
            "fax_per_page_inbox": 200,  # 최대 100 초과
            "language": "en",
        })
        assert resp.status_code == 200  # 폼 재표시

class TestErrorHandlers:
    def test_404_returns_template(self, client):
        resp = client.get("/nonexistent-path-xyz")
        assert resp.status_code == 404
        assert b"404" in resp.data

    def test_500_handler_registered(self, app):
        # 에러 핸들러가 등록되었는지 확인
        assert 500 in app.error_handler_spec[None]

class TestProductionConfig:
    def test_missing_secret_key_raises(self, app):
        from avantfax.app import validate_production_config
        app.config["ENV"] = "production"
        app.config["SECRET_KEY"] = "dev-secret-key"
        app.config["DATABASE_URL"] = "postgresql://..."
        with pytest.raises(RuntimeError, match="SECRET_KEY"):
            validate_production_config(app)

    def test_missing_database_url_raises(self, app):
        from avantfax.app import validate_production_config
        app.config["ENV"] = "production"
        app.config["SECRET_KEY"] = "real-secret"
        app.config.pop("DATABASE_URL", None)
        with pytest.raises(RuntimeError, match="DATABASE_URL"):
            validate_production_config(app)
```

---

## TailwindCSS 개발 vs 운영

| 환경 | 방법 |
|------|------|
| 개발 | `base.html`에 CDN 태그 (`<script src="https://cdn.tailwindcss.com">`) |
| 운영 | `scripts/build_css.sh` 실행 후 `tailwind.min.css` 사용 |

```html
{# base.html #}
{% if config.DEBUG %}
  <script src="https://cdn.tailwindcss.com"></script>
{% else %}
  <link href="{{ url_for('static', filename='css/tailwind.min.css') }}" rel="stylesheet">
{% endif %}
```

---

## 최종 배포 체크리스트

- [ ] `SECRET_KEY` 강력한 무작위 값으로 설정
- [ ] `DATABASE_URL` 운영 PostgreSQL 연결 확인
- [ ] `uv run alembic upgrade head` 운영 DB에 적용
- [ ] TailwindCSS 빌드: `bash scripts/build_css.sh`
- [ ] `podman-compose up -d` 컨테이너 기동 확인
- [ ] `/healthz` 엔드포인트 200 응답 확인
- [ ] 로그인 → 인박스 → 팩스 보기 → 팩스 전송 골든 패스 수동 확인
- [ ] 전체 테스트 통과: `uv run pytest --cov-fail-under=90`

---

## 완료 기준
- [ ] 사용자 설정 페이지 저장 동작
- [ ] 404/403/500 에러 페이지 표시
- [ ] TailwindCSS 빌드 스크립트 동작
- [ ] 운영용 Podman Compose 설정 완성
- [ ] Dockerfile 빌드 성공
- [ ] 운영 환경 필수 설정 누락 시 즉시 실패
- [ ] 모든 Phase 테스트 합산 커버리지 90% 이상
