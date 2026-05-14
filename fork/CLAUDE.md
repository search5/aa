# AvantFAX Python Rewrite — CLAUDE.md

> **이 파일은 Claude Code 전용 지시 파일입니다.**
> 코드 참조 대상이 아닙니다.

---

## 파일 참조 정책 (CRITICAL)

- **참조 허용**: `fork/` 디렉터리 내 모든 파일 (이 CLAUDE.md 제외)
- **참조 금지**: 상위 디렉터리의 PHP 소스 (`../avantfax/`, `../includes/` 등)
- 이 프로젝트는 PHP 코드의 번역이 아닌 **Python 기반의 완전한 재작성(clean rewrite)**입니다.
- 원본 로직이 필요할 경우 반드시 사용자에게 확인을 요청하고, 직접 PHP 코드를 참조하지 않습니다.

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
cd fork
uv init --package avantfax
uv python pin 3.14
```

### 의존성 설치
```bash
uv add flask sqlalchemy alembic "psycopg[binary]" bcrypt flask-wtf python-dotenv pillow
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

# 중지
podman stop avantfax-db && podman rm avantfax-db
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

### 테스트 실행
```bash
# 전체 (커버리지 포함)
uv run pytest --cov=src/avantfax --cov-report=term-missing --cov-fail-under=90

# 특정 모듈
uv run pytest tests/unit/test_auth.py -v

# 빠른 실행 (커버리지 없이)
uv run pytest -x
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
fork/
├── CLAUDE.md                          # 이 파일 (코드 참조 제외)
├── COPYING.txt                        # GPL v2 전문
├── README.md
├── pyproject.toml                     # uv 패키지 설정
├── .python-version                    # 3.14
├── .env.example                       # 환경변수 템플릿
├── alembic.ini
├── alembic/
│   ├── env.py
│   └── versions/
├── tailwind.config.js
├── src/
│   └── avantfax/
│       ├── __init__.py
│       ├── app.py                     # Flask app factory (create_app)
│       ├── config.py                  # DevelopmentConfig / TestingConfig / ProductionConfig
│       ├── extensions.py              # db (SQLAlchemy), 기타 확장
│       ├── models/
│       │   ├── __init__.py
│       │   ├── user.py                # UserAccount, UserPasswords
│       │   ├── fax.py                 # FaxArchive (inbox/outbox/archive 통합)
│       │   ├── address_book.py        # AddressBook, AddressBookFAX, AddressBookEmail
│       │   ├── distribution_list.py   # DistroList
│       │   ├── routing.py             # DIDRoute, BarcodeRoute
│       │   ├── modem.py               # Modems
│       │   ├── cover.py               # CoverPages
│       │   ├── category.py            # FaxCategory
│       │   ├── config.py              # DynConf
│       │   └── syslog.py              # SysLog
│       ├── auth/
│       │   ├── __init__.py
│       │   ├── routes.py              # /login, /logout, /forgot, /change-password
│       │   ├── forms.py               # WTForms
│       │   ├── decorators.py          # @login_required, @admin_required
│       │   └── utils.py               # bcrypt helpers, CSRF, session
│       ├── inbox/
│       │   ├── __init__.py
│       │   └── routes.py
│       ├── outbox/
│       │   ├── __init__.py
│       │   └── routes.py
│       ├── archive/
│       │   ├── __init__.py
│       │   └── routes.py
│       ├── sendfax/
│       │   ├── __init__.py
│       │   ├── routes.py
│       │   └── hylafax.py             # HylaFAX sendfax 명령 래퍼
│       ├── addressbook/
│       │   ├── __init__.py
│       │   └── routes.py
│       ├── admin/
│       │   ├── __init__.py
│       │   ├── routes.py
│       │   └── forms.py
│       ├── api/                       # AJAX JSON 엔드포인트
│       │   ├── __init__.py
│       │   └── routes.py
│       ├── fax_view/
│       │   ├── __init__.py
│       │   └── routes.py              # TIFF/PDF 렌더링, 회전
│       ├── mail/
│       │   ├── __init__.py
│       │   └── mailer.py              # SMTP 이메일 발송
│       ├── templates/
│       │   ├── base.html              # TailwindCSS base layout
│       │   ├── auth/
│       │   │   ├── login.html
│       │   │   ├── forgot.html
│       │   │   └── change_password.html
│       │   ├── inbox/
│       │   ├── outbox/
│       │   ├── archive/
│       │   ├── sendfax/
│       │   ├── addressbook/
│       │   ├── admin/
│       │   └── errors/
│       │       ├── 404.html
│       │       └── 500.html
│       └── static/
│           ├── css/
│           └── js/
├── tests/
│   ├── conftest.py                    # DB fixture, app fixture, 공통 factory
│   ├── unit/
│   │   ├── test_models_user.py
│   │   ├── test_models_fax.py
│   │   ├── test_auth_utils.py
│   │   ├── test_auth_routes.py
│   │   ├── test_inbox_routes.py
│   │   ├── test_outbox_routes.py
│   │   ├── test_archive_routes.py
│   │   ├── test_sendfax_routes.py
│   │   ├── test_addressbook_routes.py
│   │   ├── test_admin_routes.py
│   │   └── test_api_routes.py
│   └── integration/
│       ├── test_auth_flow.py          # 로그인~세션~로그아웃 전체 흐름
│       ├── test_fax_lifecycle.py      # 수신→할당→아카이브 흐름
│       └── test_sendfax_flow.py
└── scripts/
    ├── podman_db_start.sh
    └── podman_db_stop.sh
```

---

## 데이터베이스 모델 (원본 스키마 기반)

### UserAccount → `User`
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | Integer PK | uid |
| name | String(40) | 표시 이름 |
| username | String(40) UNIQUE NOT NULL | 로그인 ID |
| password_hash | String(255) NOT NULL | bcrypt 해시 |
| email | String(99) NOT NULL | |
| email_sig | Text | 이메일 서명 |
| user_tsi | String(100) | TSI 식별자 |
| from_company | String(150) | |
| from_location | String(150) | |
| from_voicenumber | String(150) | |
| from_faxnumber | String(150) | |
| coverpage_id | Integer FK(CoverPage) | |
| fax_per_page_inbox | Integer | 인박스 페이지당 팩스 수 |
| fax_per_page_archive | Integer | 아카이브 페이지당 팩스 수 |
| is_superuser | Boolean | |
| can_delete | Boolean | |
| is_admin | Boolean | |
| language | String(5) | 'en', 'ko' 등 |
| modem_devs | Text | 허용 모뎀 목록 (JSON 변환) |
| did_routing | Text | DID 라우팅 (JSON 변환) |
| fax_cats | Text | 팩스 카테고리 (JSON 변환) |
| pwd_expire | Date | 비밀번호 만료일 |
| pwd_cycle | Integer | 비밀번호 교체 주기(일) |
| pwd_reuse | Boolean | 이전 비밀번호 재사용 금지 |
| was_reset | Boolean | 초기화된 계정 여부 |
| acc_enabled | Boolean | |
| deleted | Boolean | soft delete |
| any_modem | Boolean | 모든 모뎀 사용 가능 |
| last_login | DateTime | |
| last_ip | String(45) | IPv6 대응 |

### UserPasswords → `UserPassword`
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | Integer PK | |
| user_id | Integer FK(User) | |
| pwd_hash | String(255) | 과거 비밀번호 해시 (재사용 방지) |

### FaxArchive → `Fax`
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | Integer PK | |
| fax_number_id | Integer | |
| company_id | Integer FK(AddressBook) | |
| fax_path | String(255) NOT NULL | 파일 경로 |
| pages | Integer | |
| category_id | Integer FK(FaxCategory) | |
| did_route_id | Integer FK(DIDRoute) | |
| description | Text | |
| last_operation | DateTime | |
| last_mod_user | Integer FK(User) | |
| last_mod_date | DateTime | |
| arch_stamp | DateTime | 아카이브 시각 |
| modem_dev | String(10) | |
| user_id | Integer FK(User) | |
| orig_fax_num | String(20) | 원본 팩스 번호 |
| fax_content | Text | OCR 내용 |
| is_inbox | Boolean DEFAULT TRUE | True=수신, False=발신 |

### AddressBook → `AddressBook`
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | Integer PK | |
| company | String(255) | 회사명 |

### AddressBookFAX → `AddressBookFax`
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | Integer PK | |
| address_book_id | Integer FK(AddressBook) | |
| fax_number | String(20) NOT NULL | |
| email | String(100) | |
| description | String(30) | |
| to_person | String(150) | |
| to_location | String(150) | |
| to_voicenumber | String(150) | |
| category_id | Integer FK(FaxCategory) | |
| fax_from | Integer | |
| fax_to | Integer | |
| printer | String(100) | |

### AddressBookEmail → `AddressBookEmail`
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | Integer PK | |
| address_book_id | Integer FK(AddressBook) | |
| contact_name | String(255) | |
| contact_email | String(255) NOT NULL | |

### DistroList → `DistributionList`
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | Integer PK | |
| list_name | String(255) NOT NULL | |
| list_data | Text | 연락처 JSON |
| last_mod_date | DateTime | |
| last_mod_user | Integer FK(User) | |

### Modems → `Modem`
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | Integer PK | |
| device | String(10) NOT NULL | |
| alias | String(40) | |
| contact | String(100) | 알림 이메일 |
| printer | String(100) | |
| category_id | Integer FK(FaxCategory) | |

### DIDRoute → `DIDRoute`
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | Integer PK | |
| route_code | String(10) NOT NULL | |
| alias | String(40) | |
| contact | String(100) | 알림 이메일 |
| printer | String(100) | |
| category_id | Integer FK(FaxCategory) | |

### BarcodeRoute → `BarcodeRoute`
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | Integer PK | |
| barcode | Text | |
| alias | String(40) | |
| contact | String(100) | |
| printer | String(100) | |
| category_id | Integer FK(FaxCategory) | |

### CoverPages → `CoverPage`
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | Integer PK | |
| title | String(64) NOT NULL | |
| file | String(255) NOT NULL | |

### FaxCategory → `FaxCategory`
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | Integer PK | |
| name | String(30) | |

### DynConf → `DynConf`
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | Integer PK | |
| device | String(20) | 장치 (블랙리스트용) |
| call_id | String(100) | 발신자 ID |

### SysLog → `SysLog`
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | Integer PK | |
| log_date | DateTime | |
| log_text | Text | |

---

## 개발 단계 (Phase Roadmap)

### Phase 1 — 프로젝트 부트스트랩
**목표**: 빌드/테스트 파이프라인 완성, 빈 Flask 앱 실행 확인

- [ ] `uv init --package avantfax` 실행
- [ ] `uv python pin 3.14`
- [ ] 의존성 추가 (Flask, SQLAlchemy, Alembic, psycopg, bcrypt, Flask-WTF, python-dotenv, Pillow)
- [ ] 개발 의존성 추가 (pytest, pytest-cov, pytest-flask, factory-boy)
- [ ] `pyproject.toml`에 pytest + coverage 설정 추가
- [ ] Flask app factory (`create_app`) 작성
- [ ] Config 클래스 3종 (`DevelopmentConfig`, `TestingConfig`, `ProductionConfig`)
- [ ] `extensions.py` — SQLAlchemy `db` 인스턴스
- [ ] Podman PostgreSQL 시작/종료 스크립트
- [ ] Alembic 초기화
- [ ] `.env.example` 작성
- [ ] COPYING.txt (GPL v2) 복사
- [ ] **테스트**: app factory 생성 테스트, config 분기 테스트

### Phase 2 — 데이터베이스 모델
**목표**: 모든 SQLAlchemy 모델 정의 + Alembic 마이그레이션

순서: User → Fax → AddressBook → DistributionList → Routing → Modem → Cover → Category → DynConf → SysLog

각 모델마다:
1. 테스트 작성 (생성, 유효성, 관계)
2. 모델 구현
3. Alembic revision 생성
4. 마이그레이션 적용 후 테스트 통과 확인

### Phase 3 — 인증 (Authentication)
**목표**: 보안 기반 완성

- [ ] 로그인 / 로그아웃
- [ ] Flask 세션 기반 인증 (`session['user_id']`)
- [ ] bcrypt 비밀번호 해시 (work factor 12)
- [ ] CSRF 토큰 (Flask-WTF)
- [ ] `@login_required` 데코레이터
- [ ] `@admin_required` 데코레이터
- [ ] 비밀번호 만료 체크 → `/change-password` 강제 리다이렉트
- [ ] 비밀번호 변경 (이전 비밀번호 재사용 방지)
- [ ] 비밀번호 초기화 (이메일 링크)
- [ ] 로그인 실패 횟수 기록 (DB)
- [ ] **테스트**: 로그인 성공/실패, 세션 지속, CSRF 차단, 만료 처리

### Phase 4 — 인박스 / 아웃박스 / 아카이브
**목표**: 핵심 팩스 조회 기능 구현

- [ ] 인박스 목록 (페이지네이션, 정렬, 필터)
- [ ] 팩스 할당 (사용자에게 assign)
- [ ] 팩스 노트 설정
- [ ] 팩스 삭제 (단건/다건)
- [ ] 아카이브 이동 (수신/발신)
- [ ] 아웃박스 목록
- [ ] 아카이브 목록 (수신/발신 분리)
- [ ] **테스트**: 목록 조회, 권한 검사, 페이지네이션, 아카이브 이동

### Phase 5 — 팩스 보기
**목표**: TIFF/PDF 렌더링

- [ ] TIFF → PNG 변환 (Pillow)
- [ ] PDF 직접 제공 (send_file)
- [ ] 페이지별 이미지 제공 (AJAX)
- [ ] 팩스 회전 (90°)
- [ ] 팩스 재전송 (refax)
- [ ] 전송 보고서 (txreport)
- [ ] **테스트**: 변환 로직, 권한 검사, 잘못된 파일 처리

### Phase 6 — 팩스 전송
**목표**: HylaFAX sendfax 연동

- [ ] 파일 업로드 (PDF/TIFF/PS)
- [ ] 커버 페이지 선택
- [ ] 수신자 입력 (주소록 검색 / 수동 입력)
- [ ] 배포 목록 지원
- [ ] HylaFAX `sendfax` 명령 래퍼 (subprocess)
- [ ] 업로드 파일 유효성 검사
- [ ] **테스트**: 파일 업로드, HylaFAX 명령 mock, 유효성 검사

### Phase 7 — 주소록 / 연락처
**목표**: 주소록 CRUD 완성

- [ ] 회사 주소록 CRUD
- [ ] 팩스 연락처 CRUD
- [ ] 이메일 연락처 CRUD
- [ ] 배포 목록 CRUD
- [ ] CSV 가져오기 / 내보내기
- [ ] **테스트**: CRUD 각 동작, CSV 파싱, 중복 처리

### Phase 8 — 관리자 패널
**목표**: 어드민 기능 전체

- [ ] 사용자 관리 (생성, 수정, 삭제, 활성화/비활성화)
- [ ] 모뎀 설정
- [ ] DID 라우팅
- [ ] 바코드 라우팅
- [ ] Fax-to-Email 규칙
- [ ] 팩스 카테고리
- [ ] 커버 페이지
- [ ] 동적 설정 (블랙리스트 등)
- [ ] 시스템 로그 조회
- [ ] **테스트**: 관리자 권한 검사, CRUD, 비관리자 차단

### Phase 9 — API (AJAX 엔드포인트)
**목표**: JSON API 레이어 — 프론트 AJAX 연동

- [ ] 인박스 새로고침
- [ ] 팩스 삭제/아카이브 (다건)
- [ ] 주소록 검색 (자동완성)
- [ ] 모뎀 상태 조회
- [ ] 팩스 노트 설정
- [ ] 배포 목록 연락처 조회
- [ ] **테스트**: 각 엔드포인트 응답 형식, 인증 필요 여부

### Phase 10 — 이메일 연동
**목표**: 팩스 수신/발신 알림

- [ ] SMTP 설정 (config 기반)
- [ ] 팩스 수신 알림 이메일
- [ ] 이메일→팩스 파싱 (수신 처리 스크립트)
- [ ] **테스트**: SMTP mock, 메일 내용 검증

### Phase 11 — 설정 & 마무리
**목표**: 운영 준비 완료

- [ ] 사용자 설정 페이지 (개인정보, 서명, 커버, 언어)
- [ ] TailwindCSS 빌드 파이프라인 (standalone CLI)
- [ ] 404 / 500 에러 페이지
- [ ] 구조적 로깅
- [ ] Health check 엔드포인트 (`/healthz`)
- [ ] Podman Compose (운영용)
- [ ] 환경변수 유효성 검사 (시작 시)

---

## 인증 설계

### 세션 구조
```python
session = {
    'user_id': int,
    'username': str,
    'is_admin': bool,
    'csrf_token': str,   # 요청마다 갱신
    'logged_in_at': float,
}
```

### 비밀번호 정책
- 해시: bcrypt (work factor 12)
- 최소 8자
- 재사용 금지: `UserPassword` 테이블에서 이전 N개 해시 비교
- 만료: `pwd_expire` 날짜 초과 시 로그인 후 변경 페이지로 강제 이동

### CSRF 보호
- Flask-WTF의 `CSRFProtect` 사용
- 모든 POST/PUT/DELETE 요청에 `{{ form.hidden_tag() }}` 또는 `X-CSRFToken` 헤더 필요

---

## TailwindCSS 통합

```html
<!-- 개발: CDN -->
<script src="https://cdn.tailwindcss.com"></script>

<!-- 운영: 빌드된 CSS -->
<link href="{{ url_for('static', filename='css/tailwind.min.css') }}" rel="stylesheet">
```

빌드:
```bash
# standalone CLI 사용 (npm 불필요)
./tailwindcss -i src/avantfax/static/css/input.css \
              -o src/avantfax/static/css/tailwind.min.css \
              --minify
```

---

## 테스트 가이드라인

### conftest.py 핵심 픽스처
```python
@pytest.fixture(scope="session")
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def auth_client(client, user_factory):
    user = user_factory.create()
    client.post("/auth/login", data={"username": user.username, "password": "testpass"})
    return client
```

### 테스트 작성 규칙
- **단위 테스트**: 외부 I/O(DB, 파일시스템, HylaFAX)는 모두 mock
- **통합 테스트**: 실제 PostgreSQL 테스트 DB 사용 (포트 5433)
- 테스트 파일명: `test_<모듈명>.py`
- 테스트 함수명: `test_<동작>_<조건>_<기대결과>()`
- 커버리지 리포트: `--cov-report=term-missing` 으로 누락 라인 확인

### pyproject.toml 테스트 설정
```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "--cov=src/avantfax --cov-report=term-missing --cov-fail-under=90"

[tool.coverage.run]
source = ["src/avantfax"]
omit = ["*/migrations/*", "*/tests/*"]

[tool.coverage.report]
exclude_lines = [
    "pragma: no cover",
    "if TYPE_CHECKING:",
    "raise NotImplementedError",
]
```

---

## 환경변수 (.env.example)

```dotenv
FLASK_ENV=development
SECRET_KEY=change-me-in-production
DATABASE_URL=postgresql+psycopg://avantfax:avantfax_dev@localhost:5432/avantfax
TEST_DATABASE_URL=postgresql+psycopg://avantfax:avantfax_test@localhost:5433/avantfax_test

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

---

## 주요 의존성 목록

```toml
[project]
name = "avantfax"
requires-python = ">=3.14"
dependencies = [
    "flask>=3.1",
    "sqlalchemy>=2.0",
    "alembic>=1.13",
    "psycopg[binary]>=3.2",
    "bcrypt>=4.2",
    "flask-wtf>=1.2",
    "python-dotenv>=1.0",
    "pillow>=11.0",
]

[dependency-groups]
dev = [
    "pytest>=8.3",
    "pytest-cov>=6.0",
    "pytest-flask>=1.3",
    "factory-boy>=3.3",
]
```
