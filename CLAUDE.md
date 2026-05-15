# AvantFAX Python Rewrite — CLAUDE.md

> **이 파일은 Claude Code 전용 지시 파일입니다.**
> 코드 참조 대상이 아닙니다.

---

## 파일 참조 정책 (CRITICAL)

- 이 프로젝트는 PHP 코드의 번역이 아닌 **Python 기반의 완전한 재작성(clean rewrite)**입니다.
- 원본 로직이 필요할 경우 직접 PHP 코드를 참조합니다.

---

## 프로젝트 개요

| 항목 | 내용 |
|------|------|
| 프로젝트명 | AvantFAX (Python Edition) |
| 원본 | AvantFAX 3.4.1 (PHP + MySQL + Smarty) |
| 목표 | HylaFAX 팩스 서버용 웹 프론트엔드를 Python으로 재구현 |
| 라이선스 | GNU GPL v2 (반드시 유지) |

---

## 기술 스택

| 컴포넌트 | 기술 |
|----------|------|
| 언어 | Python 3.14 |
| 패키지 관리 | uv |
| 웹 프레임워크 | Flask |
| ORM | SQLAlchemy 2.x |
| DB 마이그레이션 | Alembic |
| 데이터베이스 (운영) | PostgreSQL |
| 데이터베이스 (개발) | PostgreSQL — Podman 컨테이너 |
| UI | TailwindCSS |
| 템플릿 엔진 | Jinja2 (Flask 내장) |
| 인증 | 자체 구현 (bcrypt + CSRF + 세션) |
| 테스트 | pytest + pytest-cov |
| 커버리지 목표 | **90% 이상 (필수)** |

---

## 개발 규칙 (MANDATORY)

1. **TDD 필수** — 구현 코드보다 테스트를 먼저 작성합니다.
2. **커버리지 ≥ 90%** — `--cov-fail-under=90` 옵션으로 강제 적용합니다.
3. **모든 Python 실행** → `uv run <명령>` 사용
4. **패키지 설치** → `uv add <패키지>`
5. **패키지 제거** → `uv remove <패키지>`
6. **절대 금지**: `pip install` 직접 실행
7. **초기화**: `uv init --package`
8. 모든 소스 파일 최상단에 GPL v2 라이선스 헤더 포함

### GPL v2 파일 헤더 템플릿
```python
# AvantFAX Python Edition
# Copyright (C) <year> <author>
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
```

---

## 주요 명령어

### 프로젝트 초기화 (최초 1회)
```bash
uv init --package
uv python pin 3.14
```

### 의존성 설치
```bash
uv add flask sqlalchemy alembic "psycopg[binary]" bcrypt flask-wtf python-dotenv pillow flask-sqlalchemy email-validator
uv add --dev pytest pytest-cov pytest-flask factory-boy
```

### 개발 DB 시작 (Podman)
```bash
podman run -d \
  --name avantfax-db \
  -e POSTGRES_DB=avantfax \
  -e POSTGRES_USER=avantfax \
  -e POSTGRES_PASSWORD=avantfax_dev \
  -p 5432:5432 \
  postgres:17-alpine
```

### 테스트 DB (별도 포트)
```bash
podman run -d \
  --name avantfax-test-db \
  -e POSTGRES_DB=avantfax_test \
  -e POSTGRES_USER=avantfax \
  -e POSTGRES_PASSWORD=avantfax_test \
  -p 5433:5432 \
  postgres:17-alpine
```

### Flask 개발 서버
```bash
uv run flask --app src/avantfax/app run --debug
```

### TailwindCSS 빌드 (하이브리드: 유틸리티 + @layer components)
```bash
# 최초 1회 의존성 설치
npm install

# 1회 빌드 (minify) → src/avantfax/static/css/tailwind.css 생성
npm run build:css

# 템플릿 수정하며 자동 재빌드
npm run watch:css
```
- 입력: `src/avantfax/static/css/tailwind.input.css`
  (`@import "tailwindcss"` + 레거시 컴포넌트 클래스를 `@layer components`로 포팅)
- 출력: `src/avantfax/static/css/tailwind.css` (모든 템플릿이 이 파일을 link)
- CDN(`cdn.tailwindcss.com`)은 사용하지 않음 — 반드시 로컬 빌드 결과를 커밋

### 테스트 실행
```bash
# 전체 (커버리지 포함)
uv run pytest

# 특정 모듈
uv run pytest tests/unit/test_auth.py -v

# 빠른 실행 (커버리지 없이)
uv run pytest -x --no-cov
```

### DB 마이그레이션
```bash
uv run alembic upgrade head
uv run alembic revision --autogenerate -m "add user table"
uv run alembic downgrade -1
```

---

## 디렉터리 구조

```
aa/
├── CLAUDE.md                          # 이 파일
├── COPYING.txt                        # GPL v2 전문
├── README.md
├── pyproject.toml                     # uv 패키지 설정
├── .python-version                    # 3.14
├── .env.example                       # 환경변수 템플릿
├── alembic.ini
├── alembic/
│   ├── env.py
│   └── versions/                      # 마이그레이션 파일
├── src/
│   └── avantfax/
│       ├── __init__.py
│       ├── app.py                     # Flask app factory (create_app)
│       ├── config.py                  # DevelopmentConfig / TestingConfig / ProductionConfig
│       ├── config_validation.py       # 시작 시 환경변수 검증
│       ├── extensions.py              # db (SQLAlchemy), csrf (CSRFProtect)
│       ├── models/
│       │   ├── __init__.py
│       │   ├── user.py                # User, UserPassword
│       │   ├── fax.py                 # Fax (inbox/outbox/archive 통합)
│       │   ├── address_book.py        # AddressBook, AddressBookFax, AddressBookEmail
│       │   ├── distribution_list.py   # DistributionList
│       │   ├── routing.py             # DIDRoute, BarcodeRoute
│       │   ├── modem.py               # Modem
│       │   ├── cover.py               # CoverPage
│       │   ├── category.py            # FaxCategory
│       │   ├── config.py              # DynConf
│       │   └── syslog.py              # SysLog
│       ├── auth/
│       │   ├── __init__.py
│       │   ├── routes.py              # /login, /logout, /forgot, /change-password
│       │   ├── forms.py               # LoginForm, ChangePasswordForm, ForgotForm
│       │   ├── decorators.py          # @login_required, @admin_required
│       │   ├── utils.py               # bcrypt helpers, CSRF, session
│       │   └── plugins.py             # PAMAuth, PWAuth (인증 플러그인)
│       ├── inbox/
│       │   ├── __init__.py
│       │   └── routes.py              # 인박스 CRUD
│       ├── outbox/
│       │   ├── __init__.py
│       │   └── routes.py              # 아웃박스 목록
│       ├── archive/
│       │   ├── __init__.py
│       │   └── routes.py              # 아카이브 목록 (type 필터)
│       ├── sendfax/
│       │   ├── __init__.py
│       │   ├── routes.py              # 팩스 전송 (커버페이지 포함)
│       │   └── hylafax.py             # sendfax 명령 래퍼
│       ├── addressbook/
│       │   ├── __init__.py
│       │   └── routes.py              # 주소록 CRUD
│       ├── admin/
│       │   ├── __init__.py
│       │   ├── routes.py              # 관리자 CRUD
│       │   └── forms.py               # AdminForm
│       ├── api/                       # AJAX JSON 엔드포인트
│       │   ├── __init__.py
│       │   └── routes.py              # 20+ 엔드포인트
│       ├── fax_view/
│       │   ├── __init__.py
│       │   └── routes.py              # TIFF/PDF 렌더링, 회전
│       ├── mail/
│       │   ├── __init__.py
│       │   └── mailer.py              # SMTP 이메일 발송
│       ├── settings/
│       │   ├── __init__.py
│       │   └── routes.py              # 사용자 설정
│       ├── cli/                       # CLI 유지보수/훅 스크립트
│       │   ├── __init__.py
│       │   ├── avantfaxcron.py        # 정기 유지보수
│       │   ├── import_users.py        # 대량 사용자 가져오기
│       │   ├── import_archive.py      # 대량 팩스 가져오기
│       │   ├── import_blacklist.py    # 블랙리스트 가져오기
│       │   ├── ocr_import.py          # OCR 처리
│       │   ├── create_thumbnails.py   # 썸네일 재생성
│       │   ├── reroute.py             # 팩스-이메일 경로 변경
│       │   ├── phb_export.py          # 전화번호부 내보내기
│       │   ├── faxrcvd.py             # HylaFAX 수신 훅
│       │   ├── notify.py              # HylaFAX 전송 알림 훅
│       │   ├── dynconf.py             # 착신 거부 훅
│       │   └── faxcover.py            # 커버 페이지 생성기
│       ├── templates/
│       │   ├── base.html              # TailwindCSS base layout (CSRF meta + HTMX 헤더 포함)
│       │   └── errors/
│       │       ├── 404.html
│       │       └── 500.html
│       └── static/
│           ├── css/
│           │   ├── tailwind.input.css # Tailwind 입력 (@import + @layer components)
│           │   └── tailwind.css       # 빌드 결과 (npm run build:css)
│           └── js/
├── tests/
│   ├── conftest.py                    # DB fixture, app fixture
│   ├── unit/
│   │   ├── test_app.py                # App factory 테스트
│   │   ├── test_models_user.py        # User 모델 테스트
│   │   ├── test_models_fax.py         # Fax 모델 테스트
│   │   ├── test_models_address_book.py
│   │   ├── test_models_distribution_list.py
│   │   ├── test_models_routing.py
│   │   ├── test_models_modem.py
│   │   ├── test_models_cover.py
│   │   ├── test_models_category.py
│   │   ├── test_models_dynconf.py
│   │   ├── test_models_syslog.py
│   │   ├── test_auth_utils.py         # Auth 유틸 테스트
│   │   ├── test_auth_routes.py        # Auth 라우트 테스트
│   │   ├── test_auth_forms.py         # Auth 폼 테스트
│   │   ├── test_auth_plugins.py       # PAM/PWAuth 플러그인 테스트
│   │   ├── test_inbox_routes.py
│   │   ├── test_outbox_routes.py
│   │   ├── test_archive_routes.py
│   │   ├── test_fax_view_routes.py
│   │   ├── test_sendfax_routes.py
│   │   ├── test_addressbook_routes.py
│   │   ├── test_admin_routes.py
│   │   ├── test_api_routes.py         # API/AJAX 엔드포인트 테스트
│   │   ├── test_mailer.py             # 메일러 테스트
│   │   ├── test_settings_routes.py    # 설정 테스트
│   │   ├── test_config_validation.py  # 설정 검증 테스트
│   │   ├── test_hylafax.py            # HylaFAX 명령어 테스트
│   │   ├── test_cli_scripts.py        # CLI 유지보수 테스트
│   │   └── test_cli_hooks.py          # CLI 훅 테스트
│   └── integration/
├── scripts/
│   ├── podman_db_start.sh
│   ├── podman_db_stop.sh
│   ├── avantfax-cron.sh
│   ├── import-users.sh
│   ├── import-archive.sh
│   ├── import-blacklist.sh
│   ├── ocr-import.sh
│   ├── create-thumbnails.sh
│   ├── reroute.sh
│   ├── phb-export.sh
│   ├── faxrcvd.sh
│   ├── notify.sh
│   ├── dynconf.sh
│   └── faxcover.sh
├── avantfax/                          # PHP 원본 디렉토리 (참조용)
│   ├── *.php                          # PHP 엔드포인트
│   ├── includes/                      # PHP 라이브러리
│   │   ├── templates/main_theme/templates/  # Smarty 템플릿 (변환 대상)
│   │   ├── langs/                     # 언어 파일 (24개)
│   │   ├── config.php
│   │   ├── functions.php
│   │   └── classes.php
│   ├── css/
│   ├── js/
│   ├── admin/
│   ├── ajax/
│   └── tools/
└── fork/                              # Phase 문서 디렉토리
    ├── phase-01-bootstrap.md ~ phase-11-polish.md
```

---

## PHP vs Python 구현 비교표

### 라우트/엔드포인트

| PHP 원본 | Python 구현 | HTTP Method | 설명 |
|---------|-----------|-------------|------|
| `index.php` | `GET /auth/login` | GET/POST | 로그인 |
| `logout.php` | `GET /auth/logout` | GET | 로그아웃 |
| `forgot.php` | `GET/POST /auth/forgot` | GET/POST | 비밀번호 찾기 |
| `pwdexpired.php` | `GET/POST /auth/change-password` | GET/POST | 비밀번호 변경 |
| `inbox.php` | `GET /inbox/` | GET | 인박스 목록 |
| — | `POST /inbox/<id>/assign` | POST | 팩스 할당 |
| — | `POST /inbox/<id>/note` | POST | 노트 설정 |
| — | `DELETE /inbox/<id>` | DELETE | 팩스 삭제 |
| — | `POST /inbox/<id>/archive` | POST | 아카이브 이동 |
| `outbox.php` | `GET /outbox/` | GET | 아웃박스 목록 |
| `archive.php` | `GET /archive/` | GET | 아카이브 목록 |
| `viewfax.php` | `GET /fax/<id>/page/<num>` | GET | 팩스 페이지 보기 |
| `pdf.php` | `GET /fax/<id>/pdf` | GET | PDF 다운로드 |
| `rotate.php` | `POST /fax/<id>/rotate` | POST | 팩스 회전 |
| `refax.php` | `POST /fax/<id>/refax` | POST | 팩스 재전송 |
| `txreport.php` | `GET /fax/<id>/txreport` | GET | 전송 보고서 |
| `sendfax.php` | `GET/POST /sendfax/` | GET/POST | 팩스 전송 |
| `addressbook.php` | `GET /addressbook/` | GET | 주소록 목록 |
| `addressbook_edit.php` | `POST /addressbook/` | POST | 회사 생성 |
| — | `DELETE /addressbook/<id>` | DELETE | 회사 삭제 |
| — | `GET /addressbook/<id>/faxes` | GET | 팩스 연락처 목록 |
| — | `POST /addressbook/<id>/faxes` | POST | 팩스 연락처 생성 |
| — | `DELETE /addressbook/faxes/<id>` | DELETE | 팩스 연락처 삭제 |
| `emailbook_edit.php` | `POST /addressbook/<id>/emails` | POST | 이메일 연락처 생성 |
| — | `DELETE /addressbook/emails/<id>` | DELETE | 이메일 연락처 삭제 |
| `distrolist.php` | `GET /addressbook/dlist/` | GET | 배포 목록 |
| `distrolist_edit.php` | `POST /addressbook/dlist/` | POST | 배포 목록 생성 |
| — | `DELETE /addressbook/dlist/<id>` | DELETE | 배포 목록 삭제 |
| `settings.php` | `GET/POST /settings/` | GET/POST | 사용자 설정 |
| — | `GET /healthz` | GET | Health check |
| — | `GET/POST /admin/users/` | GET/POST | 사용자 관리 |
| — | `POST /admin/users/<id>/toggle` | POST | 사용자 활성/비활성 |
| — | `DELETE /admin/users/<id>` | DELETE | 사용자 삭제 |
| `conf_modems.php` | `GET /admin/modems/` | GET | 모뎀 목록 |
| `conf_modems_edit.php` | `POST/DELETE /admin/modems/` | POST/DELETE | 모뎀 CRUD |
| `conf_didroute.php` | `POST/DELETE /admin/did-routes/` | POST/DELETE | DID 라우팅 |
| `conf_barcoderoute.php` | `POST /admin/barcode-routes/` | POST | 바코드 라우팅 |
| `fax_categories.php` | `POST/DELETE /admin/categories/` | POST/DELETE | 카테고리 |
| `conf_covers.php` | `POST/DELETE /admin/cover-pages/` | POST/DELETE | 커버 페이지 |
| `conf_dynconf.php` | `GET/POST /admin/dynconf/` | GET/POST | 동적 설정 |
| `system_logs.php` | `GET /api/admin/syslog/search` | GET | 로그 검색 |
| `system_func.php` | `POST /api/admin/system/<action>` | POST | 시스템 기능 |
| `fax2email.php` | `GET /api/admin/fax2email/` | GET | 팩스-이메일 설정 |
| `fax2email_edit.php` | `POST /api/admin/fax2email/<id>` | POST | 팩스-이메일 수정 |
| `ajax/ajaxinbox.php` | `GET /api/inbox/refresh` | GET | 인박스 새로고침 |
| `ajax/ajaxmodemstatus.php` | `GET /api/modem/status` | GET | 모뎀 상태 |
| `ajax/ajaxbook.php` | `GET /api/addressbook/search` | GET | 주소록 검색 |
| `ajax/ajaxemailbook.php` | `GET /api/addressbook/search?type=email` | GET | 이메일 검색 |
| `ajax/ajaxdlist.php` | `GET /api/distrolist/<id>/contacts` | GET | 배포 목록 연락처 |
| `ajax/ajaxprefillto.php` | `GET /api/addressbook/prefill/<fnid>` | GET | 전송폼 자동완성 |
| `ajax/ajaxdeletefaxes.php` | `POST /api/fax/batch-delete` | POST | 다건 삭제 |
| `ajax/ajaxarchivefax.php` | `POST /api/fax/batch-archive` | POST | 다건 아카이브 |
| `ajax/delete.php` | `(DELETE /inbox/<id>)` | DELETE | 단건 삭제 |
| `ajax/set_note.php` | `POST /api/fax/<id>/note` | POST | 노트 설정 |
| `ajax/faxalter.php` | `POST /api/fax/alter/<job_id>` | POST | 작업 변경 |
| `assign.php` | `POST /api/fax/<id>/assign-company` | POST | 회사 할당 |
| `email.php` | `POST /api/fax/<id>/email` | POST | 이메일 전송 |
| `upload_faxcontacts.php` | `POST /api/addressbook/vcard-import` | POST | vCard 가져오기 |

### CLI 유지보수 스크립트

| PHP 원본 | Python 구현 | 설명 |
|---------|-----------|------|
| `includes/avantfaxcron.php` | `cli/avantfaxcron.py` | 정기 유지보수 (inbox/archive/tmp 정리) |
| `includes/faxrcvd.php` | `cli/faxrcvd.py` | HylaFAX 수신 훅 |
| `includes/notify.php` | `cli/notify.py` | HylaFAX 전송 알림 훅 |
| `includes/dynconf.php` | `cli/dynconf.py` | 착신 거부 훅 |
| `includes/faxcover.php` | `cli/faxcover.py` (+ sendfax routes import) | 커버 페이지 생성기 |
| `includes/phb.php` | `cli/phb_export.py` | 전화번호부 내보내기 |
| `tools/ocr_import.php` | `cli/ocr_import.py` | OCR 처리 |
| `tools/import_users.php` | `cli/import_users.py` | 대량 사용자 가져오기 |
| `tools/import_archive.php` | `cli/import_archive.py` | 대량 팩스 가져오기 |
| `tools/import_blacklist.php` | `cli/import_blacklist.py` | 블랙리스트 가져오기 |
| `tools/create_thumbnails.php` | `cli/create_thumbnails.py` | 썸네일 재생성 |
| `tools/reroute.php` | `cli/reroute.py` | 팩스-이메일 경로 변경 |

### 인증 플러그인

| PHP 원본 | Python 구현 | 설명 |
|---------|-----------|------|
| `includes/PAMAuth.php` | `auth/plugins.py:PAMAuth` | PAM 인증 |
| `includes/PWAuth.php` | `auth/plugins.py:PWAuth` | pwauth 인증 |

---

## Smarty → Jinja2 + TailwindCSS 변환 가이드

### 템플릿 분류

| 유형 | 개수 | PHP Smarty 파일 | 변환 방식 |
|------|------|----------------|-----------|
| **레이아웃** | 2 | `header.tpl`, `footer.tpl` | `templates/base.html` (단일 Jinja2 레이아웃) |
| **전체 페이지** | 12 | `index/login.tpl`, `inbox.tpl`, `outbox.tpl`, `archive.tpl`, `viewfax.tpl`, `sendfax.tpl`, `refax.tpl`, `search.tpl`, `email.tpl`, `settings.tpl`, `forgot.tpl`, `pwdexpired.tpl` | 각각 Jinja2 템플릿 |
| **부분/Popup** | 5 | `txreport.tpl`, `faxcontacts.tpl`, `emailcontacts.tpl`, `distrocontacts.tpl`, `distrolist_helper.tpl` | `templates/includes/` 또는 모달 |
| **에디터/CRUD** | 5 | `addressbook_edit.tpl`, `emailbook_edit.tpl`, `distrolist_edit.tpl`, `addressbook.tpl`, `emailbook.tpl`, `distrolist.tpl` | 각각 Jinja2 |
| **모달 다이얼로그** | 5 | `delete.tpl`, `ajaxdeletefaxes.tpl`, `set_note.tpl`, `faxalter.tpl`, `dialog.tpl` | `templates/dialogs/` |
| **공통** | 6 | `div_top.tpl`, `div_bottom.tpl`, `minheader.tpl`, `minfooter.tpl`, `assign.tpl`, `assignx.tpl` | base.html에 통합 |

### CSS 변환 (Custom → Tailwind)

| PHP CSS 클래스 | TailwindCSS 대체 |
|----------------|-----------------|
| `#nav-top` | `fixed top-0 w-full bg-orange-600 shadow z-40` |
| `#menu-area` | `flex justify-between items-center max-w-[70em] mx-auto h-12 px-4` |
| `.main-menu-item` | `flex-1 text-center text-white hover:text-orange-200` |
| `#menu-right` | `text-right text-sm text-white` |
| `.strorange` | `font-bold text-orange-200` |
| `.inbox_div` | `flex gap-4 p-3 mb-2 border rounded-lg shadow-sm bg-white hover:shadow-md` |
| `.inbox_thumbnail` | `w-36 h-36 flex-shrink-0` |
| `.inbox_content_div` | `flex-1` |
| `.inbox_data_div` | `flex justify-between` |
| `.inbox_menu_div` | `flex gap-2 mt-2` |
| `.inbox_item` | `p-1 hover:bg-gray-100 rounded` |
| `.tableForm` | `grid grid-cols-[8em_1fr] gap-3 max-w-lg` |
| `.tableForm label` | `text-right font-medium text-gray-600` |
| `.inputsubmit` | `bg-orange-500 hover:bg-orange-600 text-white px-4 py-2 rounded transition-colors` |
| `.success` | `bg-green-100 text-green-800 p-3 rounded-md border border-green-200` |
| `.error` | `bg-red-100 text-red-800 p-3 rounded-md border border-red-200` |
| `.modem-alias` | `font-bold` |
| `.modem-free` / `.modem-wait` | `text-green-500` / `text-yellow-500 italic` |
| `.modem-send` | `text-blue-500` |
| `.modem-recv` | `text-purple-500` |
| `.ot60`, `.ob` 등 (이미지 라운드) | `rounded-lg shadow border border-gray-200` (CSS로 대체, 이미지 불필요) |
| `#sidemenu` (viewfax) | `fixed right-4 top-20 z-30 space-y-1` |
| `#faxesmenu` (viewfax) | `fixed left-4 top-20 z-30 h-32 overflow-y-auto w-24` |
| `.archiveForm` | `grid grid-cols-2 gap-6 max-w-[75em]` |
| `.archive-company` | `text-sm font-normal` |
| `.archive-description` | `text-sm font-bold` |
| `.print-hide` | `print:hidden` |
| `#footer` | `text-center text-gray-400 text-sm py-4 cursor-help` |
| `#dialog-container` | `fixed inset-0 z-50 flex items-center justify-center bg-black/50` |
| `#dialog-content` | `bg-white rounded-lg shadow-xl p-6 max-w-lg w-full` |

### JavaScript 변환 (Prototype/Scriptaculous → Vanilla JS/HTMX)

| PHP JS 코드 | Python 대체 |
|------------|------------|
| `prototype.js` + `scriptaculous.js` | **HTMX 2.x** (`htmx.org`) + **Vanilla JS** |
| `new Ajax.Request(url, options)` | `hx-get="url"` 또는 `fetch(url).then(r=>r.json())` |
| `Effect.toggle('id', 'slide')` | `element.classList.toggle('hidden')` |
| `$('elementId')` | `document.getElementById('elementId')` |
| `$('id').focus()` | `document.getElementById('id').focus()` 또는 HTML `autofocus` |
| `mkwin(url)` | `window.open(url, 'popup', 'width=640,height=500')` |
| `mkpdfwin(url)` | `window.open(url, '_blank')` |
| `dialogNote(id)` | `htmx.ajax('GET', '/api/fax/'+id+'/note', {target:'#dialog', swap:'innerHTML'}); dialog.showModal()` |
| `dialogDeleteFax(id)` | `htmx.ajax('GET', '/api/fax/'+id+'/delete-confirm', {target:'#dialog'}); dialog.showModal()` |
| `dialogFaxAlter(jid, r, owner)` | `htmx.ajax('GET', '/api/fax/alter-form?jid='+jid, {target:'#dialog'}); dialog.showModal()` |
| `archiveFax(id, next)` | `htmx.ajax('POST', '/inbox/'+id+'/archive', {target:'#fax-'+id, swap:'delete'})` |
| `archiveSelectedFaxes()` | `hx-include=".fax-check:checked" hx-post="/api/fax/batch-archive"` |
| `selectAllFaxes()` | `document.querySelectorAll('.fax-check').forEach(c=>c.checked=this.checked)` |
| `checkInbox(count)` / `addLoadEvent()` | `hx-trigger="every 30s" hx-get="/inbox/refresh-count"` |
| `CompanyList` class | `hx-get="/api/addressbook/search?q=" hx-trigger="keyup changed delay:300ms" hx-target="#company-list"` |
| `EmailList`, `EmailListID` classes | `hx-get="/api/addressbook/search?type=email&q=" hx-trigger="keyup changed delay:300ms"` |
| `MultiSelector` class | `<input type="file" multiple>` + Vanilla JS 파일 목록 관리 |
| `preFillTo(fnid)` | `hx-get="/api/addressbook/prefill/"+fnid hx-target="#cover-fields"` |
| `closeDialog()` | `dialog.close()` |
| `gotoInbox()` | `window.location.href = '/inbox/'` |
| `init_box(useCoverpage)` | 페이지 로드 시 `const cp = document.getElementById('cp_switch')` |
| `chgtx()` | `cp.addEventListener('change', () => coverDiv.classList.toggle('hidden'))` |
| `showNextImage()` / `showDisplayedFax()` | `<img onclick="this.src=pages[++currentPage]" />` |
| `printPage()` | `window.print()` |

### base.html 템플릿 (TailwindCSS)

```html
<!DOCTYPE html>
<html lang="{{ lang|default('en') }}">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>AvantFAX - {% block title %}{% endblock %}</title>
  <!-- 로컬 빌드 CSS (cdn.tailwindcss.com 사용 금지, npm run build:css 로 생성) -->
  <link rel="stylesheet" href="/static/css/tailwind.css">
  <script src="https://unpkg.com/htmx.org@2"></script>
  {% block head_extra %}{% endblock %}
</head>
<body class="bg-gray-50 text-gray-800 min-h-screen flex flex-col">
  <!-- Navigation (모든 페이지 공통) -->
  <nav class="fixed top-0 w-full bg-orange-600 text-white shadow z-40">
    <div class="flex justify-between items-center max-w-[70em] mx-auto h-12 px-4">
      <a href="/inbox/" class="flex items-center gap-2">
        <span class="text-lg font-bold">AvantFAX</span>
      </a>
      <div class="flex gap-6 text-sm font-medium">
        <a href="/inbox/" class="hover:text-orange-200 transition">Inbox ({{ inbox_count|default(0) }})</a>
        <a href="/sendfax/" class="hover:text-orange-200 transition">Send Fax</a>
        <a href="/archive/" class="hover:text-orange-200 transition">Archive</a>
        <a href="/outbox/" class="hover:text-orange-200 transition">Outbox</a>
        <a href="/addressbook/" class="hover:text-orange-200 transition">Contacts</a>
      </div>
      <div class="text-sm text-right">
        <span class="font-bold text-orange-200">{{ user.name|default('User') }}</span><br>
        <a href="/settings/" class="hover:underline">Settings</a>
        {% if user.is_admin %} | <a href="/admin/" class="hover:underline">Admin</a>{% endif %}
        | <a href="/auth/logout" class="hover:underline">Logout</a>
      </div>
    </div>
  </nav>

  <!-- 메인 콘텐츠 -->
  <main class="flex-1 pt-16 pb-8 px-4 max-w-[70em] mx-auto w-full">
    {% for category, message in get_flashed_messages(with_categories=true) %}
      <div class="{% if category == 'error' %}bg-red-100 text-red-800 border-red-200{% else %}bg-green-100 text-green-800 border-green-200{% endif %} p-3 rounded-md border mb-4">
        {{ message }}
      </div>
    {% endfor %}
    {% block content %}{% endblock %}
  </main>

  <!-- 푸터 -->
  <footer class="text-center text-gray-400 text-sm py-4 cursor-help border-t">
    AvantFAX {{ version|default('0.1.0') }}
  </footer>

  <!-- 공통 모달 다이얼로그 -->
  <dialog id="modal-dialog" class="rounded-lg shadow-xl p-0 border-0 max-w-lg w-full">
    <div id="dialog-content" class="p-6"></div>
    <form method="dialog" class="text-right px-6 pb-4">
      <button class="px-4 py-1.5 bg-gray-100 text-gray-700 rounded hover:bg-gray-200 text-sm">Close</button>
    </form>
  </dialog>

  <script>
    document.body.addEventListener('htmx:afterSwap', function(evt) {
      if (evt.detail.target.id === 'dialog-content') {
        document.getElementById('modal-dialog').showModal();
      }
    });
  </script>
  {% block scripts %}{% endblock %}
</body>
</html>
```

### 인박스 템플릿 예시 (inbox.html)

```html
{% extends "base.html" %}
{% block title %}Inbox{% endblock %}
{% block content %}
<!-- 모뎀 상태 바 -->
<div class="flex flex-wrap gap-x-4 gap-y-1 mb-6 text-sm"
     hx-get="/api/modem/status?poll=true"
     hx-trigger="every 20s"
     hx-swap="innerHTML">
  {% for modem in modems %}
    <span class="font-bold">{{ modem.alias }}</span>
    <span class="{% if modem.class == 'idle' %}text-green-500
                 {% elif modem.class == 'sending' %}text-blue-500
                 {% elif modem.class == 'receiving' %}text-purple-500
                 {% else %}text-yellow-500 italic{% endif %}">
      [{{ modem.status }}]
    </span>
  {% endfor %}
</div>

<!-- 일괄 작업 -->
{% if faxes %}
<div class="flex items-center gap-3 mb-4 p-2 bg-gray-50 rounded border">
  <input type="checkbox" onclick="document.querySelectorAll('.fax-check').forEach(c=>c.checked=this.checked)"
         class="w-4 h-4 cursor-pointer">
  <label class="text-sm cursor-pointer select-none" onclick="this.previousElementSibling.click()">Select All</label>
  <button hx-post="/api/fax/batch-archive"
          hx-include=".fax-check:checked"
          hx-target="body"
          hx-swap="beforeend"
          class="ml-auto px-3 py-1 bg-blue-500 text-white rounded text-sm hover:bg-blue-600 transition">
    Archive Selected
  </button>
  <button hx-post="/api/fax/batch-delete"
          hx-include=".fax-check:checked"
          hx-target="body"
          hx-swap="beforeend"
          class="px-3 py-1 bg-red-500 text-white rounded text-sm hover:bg-red-600 transition">
    Delete Selected
  </button>
</div>
{% endif %}

<!-- 팩스 목록 -->
{% for fax in faxes %}
<div class="flex gap-4 p-3 mb-3 border rounded-lg shadow-sm bg-white hover:shadow-md transition"
     id="fax-{{ fax.id }}">
  <!-- 썸네일 + 체크박스 -->
  <div class="w-36 flex-shrink-0">
    <a href="/fax/{{ fax.id }}/page/1">
      <img src="/fax/{{ fax.id }}/page/1"
           class="w-36 h-36 object-contain border border-dashed border-orange-200 rounded"
           onerror="this.src='/static/images/no-thumb.png'">
    </a>
    <input type="checkbox" class="fax-check mt-2 block mx-auto" value="{{ fax.id }}">
  </div>
  <!-- 내용 -->
  <div class="flex-1 min-w-0">
    <div class="flex justify-between items-start">
      <div class="text-sm font-bold text-blue-600 truncate">
        <a href="javascript:void(0)"
           onclick="window.open('/api/fax/{{ fax.id }}/assign-company','popup','width=600,height=400')"
           class="hover:underline">
          FROM: {{ fax.company or fax.orig_fax_num or 'Unknown' }}
        </a>
      </div>
      <div class="text-xs text-gray-500 whitespace-nowrap ml-2">{{ fax.date }}</div>
    </div>
    <div class="text-xs text-gray-500 mt-0.5">
      PAGES: {{ fax.pages }} |
      MODEM: {{ fax.modem_dev or 'N/A' }} |
      {% if fax.description %}{{ fax.description }}{% endif %}
    </div>
    <!-- 액션 아이콘 -->
    <div class="flex gap-1 mt-2">
      <a href="/fax/{{ fax.id }}/page/1" class="p-1.5 hover:bg-gray-100 rounded text-sm" title="View">👁️</a>
      <a href="/fax/{{ fax.id }}/rotate" class="p-1.5 hover:bg-gray-100 rounded text-sm" title="Rotate">↻</a>
      <a href="/fax/{{ fax.id }}/pdf" target="_blank" class="p-1.5 hover:bg-gray-100 rounded text-sm" title="PDF">📄</a>
      <a href="/sendfax/refax/{{ fax.id }}" class="p-1.5 hover:bg-gray-100 rounded text-sm" title="Refax">↩️</a>
      <a href="javascript:void(0)" onclick="htmx.ajax('GET','/api/fax/{{ fax.id }}/email-form',{target:'#dialog-content'}); document.getElementById('modal-dialog').showModal()"
         class="p-1.5 hover:bg-gray-100 rounded text-sm" title="Email">📧</a>
      <button hx-post="/inbox/{{ fax.id }}/archive"
              hx-target="#fax-{{ fax.id }}"
              hx-swap="delete"
              class="p-1.5 hover:bg-gray-100 rounded text-sm cursor-pointer" title="Archive">📁</button>
      <button hx-delete="/inbox/{{ fax.id }}"
              hx-target="#fax-{{ fax.id }}"
              hx-swap="delete"
              class="p-1.5 hover:bg-gray-100 rounded text-sm cursor-pointer" title="Delete">🗑️</button>
    </div>
  </div>
</div>
{% else %}
<div class="text-center text-gray-400 py-16">
  <p class="text-5xl mb-4">📭</p>
  <p>No faxes in inbox</p>
</div>
{% endfor %}

<!-- 페이지네이션 -->
{% if pages > 1 %}
<div class="flex justify-center gap-1 mt-6">
  {% if page > 1 %}
    <a href="/inbox/?page={{ page - 1 }}&per_page={{ per_page }}"
       class="px-3 py-1.5 border rounded text-sm hover:bg-gray-100">← Prev</a>
  {% endif %}
  {% for p in range(1, pages + 1) %}
    <a href="/inbox/?page={{ p }}&per_page={{ per_page }}"
       class="px-3 py-1.5 border rounded text-sm {% if p == page %}bg-orange-500 text-white border-orange-500{% else %}hover:bg-gray-100{% endif %}">
      {{ p }}
    </a>
  {% endfor %}
  {% if page < pages %}
    <a href="/inbox/?page={{ page + 1 }}&per_page={{ per_page }}"
       class="px-3 py-1.5 border rounded text-sm hover:bg-gray-100">Next →</a>
  {% endif %}
</div>
{% endif %}
{% endblock %}
```

---

## 테스트 가이드라인

### conftest.py 구조
```python
@pytest.fixture(scope="function")
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def db(app):
    with app.app_context():
        yield _db
```

### 테스트 작성 규칙
- **단위 테스트**: 외부 I/O(DB, 파일시스템, HylaFAX)는 모두 mock
- 테스트 파일명: `test_<모듈명>.py`
- 테스트 함수명: `test_<동작>_<조건>_<기대결과>()`
- DB fixture는 `function` scope (각 테스트마다 격리)

---

## 환경변수 (.env.example)

```dotenv
FLASK_ENV=development
SECRET_KEY=change-me-in-production
DATABASE_URL=postgresql+psycopg://avantfax:avantfax_dev@localhost:5432/avantfax
TEST_DATABASE_URL=sqlite:///:memory:

# SMTP
MAIL_SERVER=localhost
MAIL_PORT=25
MAIL_USE_TLS=false
MAIL_USERNAME=
MAIL_PASSWORD=
MAIL_FROM=avantfax@localhost

# HylaFAX
HYLAFAX_HOST=localhost
HYLAFAX_PORT=4559

# 보안
BCRYPT_WORK_FACTOR=12
SESSION_LIFETIME_HOURS=8
MAX_LOGIN_ATTEMPTS=5
```
