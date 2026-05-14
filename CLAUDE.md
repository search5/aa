# AvantFAX Python Rewrite — GEMINI.md

> **이 파일은 CLAUDE 전용 지시 파일입니다.**

---

## 파일 참조 정책 (CRITICAL)

- 이 프로젝트는 PHP 코드의 번역이 아닌 PHP 기능을 바탕으로 한 **Python 기반의 완전한 재작성(clean rewrite)**입니다.
- 원본 로직이 필요할 경우 반드시 사용자에게 확인을 요청하고, 직접 PHP 코드를 참조합니다.
- 신규 프로젝트는 프로그램 루트 디렉터리에 합니다.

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
