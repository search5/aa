# PHP ↔ Python 템플릿 비교 분석 보고서

LSP 기반(Serena)으로 PHP Smarty 33개와 Python Jinja2 25개를 페어 비교했습니다. **결론: 디자인도 기능도 완전히 동일하지 않습니다.** 핵심 불일치를 카테고리별로 정리합니다.

---

## A. 디자인 일관성 — 치명적 문제

### A-1. base.html을 안 쓰는 페이지가 다수
PHP는 `header.tpl`/`footer.tpl`로 nav 일관성을 보장하지만, Python은 그 규칙이 깨졌습니다.

| 파일 | 사용 레이아웃 | 결과 |
|---|---|---|
| `auth/login.html` | TailwindCSS CDN(독립 HTML) | nav 없음 |
| `auth/forgot.html` | TailwindCSS CDN(독립 HTML) | nav 없음 |
| `auth/change_password.html` | TailwindCSS CDN(독립 HTML) | nav 없음 |
| `addressbook/list.html` | 독립 HTML + custom CSS | **nav 직접 작성 (base.html 불일치)** |
| `addressbook/distrolist.html` | 독립 HTML + 인라인 스타일 | **nav 직접 작성 (base.html 불일치)** |
| `addressbook/emailbook.html` | base.html 사용 ✓ | 일관성 그나마 있음 |
| `fax_view/txreport.html` | TailwindCSS CDN(독립 HTML) | print 페이지(의도적) |
| `sendfax/refax.html` | base.html + **TailwindCSS 클래스** | **CSS 라이브러리 충돌** |

### A-2. CSS 스택이 일관성 없음
- `base.html`/`inbox.html`/`outbox.html`/`archive.html`/`sendfax.html`/`viewfax.html` → 커스텀 `static/css/avantfax.css` (원본 `interface.css`의 직역)
- `auth/*.html`, `addressbook/edit.html`, `addressbook/distrolist_edit.html`, `fax_view/txreport.html`, `sendfax/refax.html` → TailwindCSS CDN
- `addressbook/list.html`, `addressbook/distrolist.html` → 인라인 스타일

CLAUDE.md는 **TailwindCSS로 통일**을 명시했지만, 절반 이상이 origin CSS를 그대로 복제했습니다.

### A-3. 다국어(i18n)가 전혀 구현되지 않음
PHP는 `{$LANG.MENU_INBOX}` 등으로 24개 언어를 지원합니다. Python은 **모든 문자열이 영어로 하드코딩**되어 있습니다.

### A-4. PHP에 있던 시각적 요소 제거됨
- 로고 이미지(`avantfax-big.png`) → 텍스트로 대체
- 메뉴 아이콘(`inbox.png`, `sendfax.png`, `archive.png`, `outbox.png`, `contacts.png`) → 텍스트만
- `accesskey` 단축키 → 모두 제거
- `SHOWSERVER_DETAILS`(서버명 표시) → 없음
- `SUPERUSER`/`IS_ADMIN` 배지 아이콘 → 없음
- 둥근 모서리 이미지(`ot*`/`ob`/`ol`/`or` + `obl`/`obr`/`otl`/`otr`) → CSS는 있으나 이미지 파일(`/static/images/odot.gif` 등)이 없음
- `archive.tpl`의 `previewImage`(마우스오버 썸네일) → JS 없음(`previewImage()` 호출만)

---

## B. 기능 누락 — 페이지별 상세

### B-1. Inbox (`inbox.tpl` → `inbox/inbox.html`)
| PHP 기능 | Python 상태 |
|---|---|
| 모뎀 4개마다 줄바꿈(`$cnt % 4`) | 누락 — 한 줄에 일렬 |
| `$INBOX_LIST_MODEM` 모뎀별 그룹화 | 누락 |
| 회사 할당 4가지 분기(`faxnumid` loadby / `assign_type c/x` / `mult_nums` 폼) | 단일 케이스만 처리 |
| `$ENABLE_DID_ROUTING` → GROUP 표시 | 누락 |
| `$ENABLE_DL_TIFF` → TIFF 다운로드 | 누락 |
| `$SESSION_CAN_DEL` 권한 체크 | 누락 — 모두에게 삭제 가능 |
| `checkInbox(count)` 자동 새 팩스 감지 | **빈 함수**(JS는 있는데 동작 없음) |
| `$FOCUS_ON_NEW_FAX`/`_POPUP` | 누락 |
| CSRF token | **없음** |

### B-2. Outbox (`outbox.tpl` → `outbox/outbox.html`)
| PHP | Python |
|---|---|
| 활성 큐(`$queue`) + 실패 큐(`$failed_queue`) 분리 | 단일 리스트만 |
| Modify(✓) / Kill(X) 액션 버튼 | **둘 다 없음**(`&nbsp;`) |
| `kill={$jid}` 처리 | 누락 |

### B-3. Archive (`archive.tpl` → `archive/archive.html`)
| PHP | Python |
|---|---|
| 회사 regex 검색 + `CompanyList` 자동완성 | 누락 |
| 회사 선택 `<select size=5>` 리스트 | 누락 |
| 카테고리 필터(`$category_list`) | 누락 |
| SUPERUSER 시 사용자 필터(`$user_list`) | 누락 |
| sentrecvd 필터 | 누락 |
| Day/Month/Year drop-down | 일부만(year 하드코딩 `2025/2026`) |
| 액션 7개(PDF/TIFF/refax/email/note/delete/txreport) | **3개만**(PDF/refax/note) |
| 회사 할당 4분기 처리 | 누락 |
| `previewImage()` 마우스오버 | 호출만 있고 정의 없음 |

### B-4. Viewfax (`viewfax.tpl` → `fax_view/viewfax.html`)
- 회사 할당 4분기 분기 → 단순화
- TIFF 다운로드 → 누락
- `$SESSION_CAN_DEL` 권한 → 누락
- `imagesArr` 페이지 배열 생성과 fade는 그나마 잘 변환됨 ✓

### B-5. Sendfax (`sendfax.tpl` → `sendfax/sendfax.html`)
| PHP | Python |
|---|---|
| `MultiSelector` 여러 파일 업로드 | **단일 파일만** |
| SUPERUSER 시 `user_tsi`, `priority` 필드 | 누락 |
| `$modem_list` 모뎀 선택 | 누락 |
| `preFillTo(fnid)` 자동완성 | 누락 |
| `MAX_FILE_SIZE` 숨김 필드 | 누락 |
| CSRF token / `_submit_check` | 누락 |
| 폼 필드명 `destinations`(복수) | `destination`(단수) ← **호환 불일치** |
| `whichcover` | `cover_id` ← 이름 변경 |

### B-6. Refax (`refax.tpl` → `sendfax/refax.html`)
Python 버전은 **대상/파일/커버페이지 토글/cover_id/to_person/regarding만 남기고** 나머지(스케줄, 모뎀, killtime, numtries, SUPERUSER 필드, 썸네일 미리보기, MultiSelector, preFillTo)를 전부 제거했습니다. sendfax 디자인과도 일치하지 않음.

### B-7. Addressbook (5개 페이지)
- `addressbook_edit.html`의 **vCard 업로드 form action이 `upload_faxcontacts.php`** ← PHP URL이 그대로 남음(잘못된 URL)
- SUPERUSER 시 카테고리 drop-down 누락
- `emailbook_edit.tpl` → **매칭 Python 파일 없음**
- 검색 입력에 `htmx` 미연결(emailbook.html은 그냥 select 옆에 input만 있음)

### B-8. Distrolist
- 디자인적으로 PHP는 `minheader`로 iframe 내부에 표시, Python의 `distrolist.html`은 base.html을 사용하지 않고 자체 nav 작성
- 큰 기능 차이는 없으나 디자인 불일치

### B-9. Settings (가장 일치도 높음)
- CSRF token 누락
- `_submit_check` 누락
- `url` 숨김 필드 누락
- `required` 표시(★) 누락
- SUPERUSER 시 `user_tsi` 필드 누락
- 비밀번호 요구사항 안내문(`$LANG.PWD_REQUIREMENTS`) 누락

### B-10. Auth (login/forgot/change_password)
- 2단 레이아웃(좌측 안내, 우측 폼, 가운데 `line.gif`) → **단일 중앙정렬로 변경**
- CSRF token 모두 누락
- `_submit_check` 누락
- `$MAX_USERNAME_SIZE`/`$MAX_PASSWD_SIZE` → 하드코딩(40, 255)
- `LOGIN_TEXT`, `NEW_PASS_DESC`, `PWD_NEEDS_RESET`, `PWD_REQUIREMENTS` 안내문구 모두 누락
- forgot 성공 시 "로그인으로 돌아가기" 버튼 → 단순 링크로 대체

### B-11. Dialogs
| PHP | Python | 차이 |
|---|---|---|
| `delete.tpl` | `delete_confirm.html` | `nextfid`(다음 fax로 이동) 누락, CSRF 누락 |
| `set_note.tpl` | `set_note.html` | `modusername`/`modlastmod`(최종 수정자) 누락 |
| `faxalter.tpl` | `faxalter.html` | **modem/numtries/killtime/sendtime/sendnow 전부 누락** — destination/priority만 남음 |
| `email.tpl` | `email_fax.html` | FROM 표시, CC/BCC 분리, filename, category, archive 체크박스 모두 누락. PDF 파일명 지정 불가 |
| `ajaxdeletefaxes.tpl` | **매칭 없음** | 다건 삭제 다이얼로그 누락 |
| `assign.tpl` | **매칭 없음** | 회사 할당 popup 누락 |
| `assignx.tpl` | **매칭 없음** | 미할당 fax 할당 popup 누락 |
| `faxcontacts.tpl` | **매칭 없음** | 팩스 연락처 검색 popup 누락 |
| `emailcontacts.tpl` | **매칭 없음** | 이메일 연락처 검색 popup 누락 |
| `distrocontacts.tpl` | **매칭 없음** | 배포목록 선택 popup 누락 |
| `search.tpl` | **매칭 없음** | OpenSearch description 누락 |

---

## C. 보안 회귀 (CRITICAL)

PHP는 **모든 POST 폼에 CSRF token + `_submit_check`** 가 있습니다.
Python 템플릿 어디에도 `{{ csrf_token() }}`이 없습니다. CLAUDE.md는 `flask-wtf` CSRF를 명시하나 템플릿에 적용되지 않았습니다.

---

## D. 권장 조치 (우선순위)

1. **CSRF 토큰을 모든 POST 폼에 추가** — 보안 회귀
2. **base.html 미사용 페이지를 모두 `{% extends "base.html" %}`로 변환** — `auth/*`, `addressbook/list.html`, `addressbook/distrolist.html`
3. **CSS 스택을 TailwindCSS로 통일**(CLAUDE.md 정책) 또는 커스텀 CSS로 통일하고 CLAUDE.md 수정
4. **누락된 dialog/popup 5종(assign/assignx/faxcontacts/emailcontacts/distrocontacts) 구현**
5. **`upload_faxcontacts.php` 같은 PHP 잔재 URL 제거**
6. **i18n 인프라 도입**(Flask-Babel) — 24개 언어 지원이 원본 핵심 기능
7. **권한 분기 복원** — `SUPERUSER`, `SESSION_CAN_DEL`, `ENABLE_DL_TIFF`, `ENABLE_DID_ROUTING`, `INBOX_LIST_MODEM`
8. **outbox 액션(Modify/Kill) 구현**
9. **archive 필터 전면 확장**(회사/카테고리/사용자/sentrecvd/year)
10. **sendfax/refax MultiSelector + preFillTo + 모뎀 선택 + 스케줄링 옵션 복원**
11. **faxalter 다이얼로그를 PHP 수준으로 확장**(modem/numtries/killtime/sendtime)
12. **email 다이얼로그 → 전체 페이지로 승격**(CC/BCC/filename/archive 체크박스 등)

지금 상태에서 PHP와 동등한 사용자 경험을 제공한다고 보기는 어렵습니다.
