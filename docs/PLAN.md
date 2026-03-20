# PLAN.md — Housing Subscribe Alert

> 작성일: 2026-03-20
> 상태: 확정
> 기반: [SPEC.md](SPEC.md)

## 1. Phase 구성 총괄

```
Phase 0: API 탐색 (1일)
    ↓
Phase 1: 데이터 수집 기반 (3일)
    ↓
Phase 2: 엑셀 생성 + AI 리포트 (3일)
    ↓
Phase 3: 멀티채널 발송 (3일)
    ↓
Phase 4: 파이프라인 통합 + 스케줄링 (2일)
    ↓
Phase 5: 안정화 + 운영 (2일)
```

총 6개 Phase, 예상 14일

---

## 2. 아키텍처 설계

### 2.1 전체 흐름

```
[공공데이터포털 API] → Collector → SQLite DB
                                      ↓
                              ┌───────┴───────┐
                              ↓               ↓
                        ExcelBuilder    ReportGenerator (GPT)
                              ↓               ↓
                          .xlsx 파일     HTML + Text 리포트
                              ↓               ↓
                              └───────┬───────┘
                                      ↓
                              ChannelDispatcher
                           ┌──────┼──────────┐
                           ↓      ↓          ↓
                        Email   Slack    KakaoTalk
                        (SMTP) (Webhook) (나에게보내기)
```

### 2.2 모듈 의존관계

```
app/utils/config.py          ← 모든 모듈이 의존
app/db/models.py             ← 모든 서비스 모듈이 의존
app/db/database.py           ← DB 세션 관리
    ↑
app/collectors/housing.py    ← config, db
    ↑
app/services/excel.py        ← db (데이터 조회)
app/services/report.py       ← db, config (GPT 호출)
    ↑
app/channels/email.py        ← config (SMTP)
app/channels/slack.py        ← config (Webhook)
app/channels/kakao.py        ← config (REST API)
    ↑
app/main.py                  ← 전체 오케스트레이션
```

### 2.3 디렉토리 구조

```
housing-subscribe-alert/
├── app/
│   ├── __init__.py
│   ├── main.py                  # CLI 엔트리포인트
│   ├── collectors/
│   │   ├── __init__.py
│   │   └── housing.py           # 공공데이터포털 API 수집기
│   ├── services/
│   │   ├── __init__.py
│   │   ├── excel.py             # 엑셀 파일 생성
│   │   └── report.py            # AI 분석 리포트 생성
│   ├── channels/
│   │   ├── __init__.py
│   │   ├── email.py             # Gmail SMTP 발송
│   │   ├── slack.py             # Slack Webhook 발송
│   │   └── kakao.py             # 카카오톡 나에게 보내기
│   ├── db/
│   │   ├── __init__.py
│   │   ├── database.py          # SQLAlchemy 엔진 + 세션
│   │   └── models.py            # ORM 모델 (3 테이블)
│   └── utils/
│       ├── __init__.py
│       └── config.py            # .env + YAML 설정 로더
├── config/
│   ├── recipients.yaml          # 수신자 목록
│   └── settings.yaml            # 수집/리포트/엑셀 설정
├── prompts/
│   └── report.txt               # AI 리포트 프롬프트 템플릿
├── tests/
│   ├── __init__.py
│   ├── conftest.py              # 공통 fixture (DB, mock 등)
│   ├── test_collector.py
│   ├── test_excel.py
│   ├── test_report.py
│   ├── test_email.py
│   ├── test_slack.py
│   ├── test_kakao.py
│   └── test_pipeline.py
├── scripts/
│   └── explore_api.py           # Phase 0: API 탐색 스크립트
├── output/                      # 생성된 파일 (날짜별)
├── docs/
│   ├── SPEC.md
│   ├── PLAN.md                  # ← 이 파일
│   └── TASK.md
├── .github/workflows/
│   └── daily_alert.yml
├── .env.example
├── .gitignore
├── pytest.ini
└── requirements.txt
```

---

## 3. Phase별 상세 계획

### Phase 0: API 탐색 (1일)

**목표**: 공공데이터포털 API 실제 호출하여 응답 구조 확인, DB 모델 설계 근거 확보

**산출물**:
- `scripts/explore_api.py` — API 엔드포인트별 호출 + 응답 구조 출력
- API 응답 필드 매핑표 (어떤 필드가 SPEC의 어떤 컬럼에 대응하는지)

**작업 내용**:
1. Swagger 문서(`infuser.odcloud.kr`)에서 사용 가능한 엔드포인트 목록 파악
2. 인증키로 실제 호출 테스트 (APT 분양정보)
3. 응답 JSON 구조 분석 → 필드명, 타입, 필수 여부 정리
4. SPEC.md 데이터 모델과 매핑 → 필요 시 SPEC 수정

**리스크**:
- API 응답 구조가 SPEC 예상과 다를 수 있음 → SPEC 역갱신
- 인코딩된 인증키 이슈 → 서비스 키 URL 디코딩 처리

---

### Phase 1: 데이터 수집 기반 (3일)

**목표**: API 데이터를 수집하여 SQLite DB에 안정적으로 저장

**산출물**:
- `app/utils/config.py` — 설정 로더
- `app/db/models.py` + `app/db/database.py` — ORM 모델 + DB 세션
- `app/collectors/housing.py` — 수집기
- `config/settings.yaml` + `.env.example`
- `tests/conftest.py` + `tests/test_collector.py`
- `pytest.ini` + `requirements.txt`

**TDD 순서**:
1. `test_config.py` → `config.py` (설정 로딩 테스트 먼저)
2. `test_db.py` → `models.py` + `database.py` (테이블 생성, CRUD 테스트)
3. `test_collector.py` → `housing.py` (mock API 응답으로 수집 로직 테스트)
4. `@pytest.mark.integration` — 실제 API 호출 통합 테스트

**핵심 설계**:
- `HousingCollector` 클래스: `collect()` → API 호출 → 파싱 → DB 저장
- 중복 방지: `announcement_id` 기준 UPSERT
- 재시도: httpx + 3회 재시도 + exponential backoff
- 상태 분류: `apply_end` 날짜 기준으로 신규/접수중/마감임박/마감 자동 판별

---

### Phase 2: 엑셀 생성 + AI 리포트 (3일)

**목표**: DB 데이터로 엑셀 파일 생성 + GPT-4o-mini 분석 리포트 생성

**산출물**:
- `app/services/excel.py` — 엑셀 생성기
- `app/services/report.py` — AI 리포트 생성기
- `prompts/report.txt` — 리포트 프롬프트 템플릿
- `tests/test_excel.py` + `tests/test_report.py`

**TDD 순서**:
1. `test_excel.py` → `excel.py`
   - 시트 3개 생성 (신규/접수중/마감임박)
   - 컬럼 헤더, 데이터 행 검증
   - 마감 임박 행 빨간 강조 서식
   - 빈 데이터 시 빈 시트 처리
2. `test_report.py` → `report.py`
   - 프롬프트 템플릿 로딩 + 변수 치환
   - mock OpenAI 클라이언트로 생성 로직 테스트
   - HTML 버전 + 텍스트 버전 동시 생성
   - 6,000자 제한 검증

**핵심 설계**:
- `ExcelBuilder`: DB 조회 → 상태별 필터 → openpyxl 시트 생성 → 파일 저장
- `ReportGenerator`: DB 조회 → 프롬프트 조립 → GPT 호출 → HTML/텍스트 파싱
- 프롬프트 구조: 오늘의 요약 → 신규 공고 분석 → 마감 임박 → 지역별 비교 → 주목 단지
- OpenAI 클라이언트 주입 패턴 (테스트 시 mock 사용)

---

### Phase 3: 멀티채널 발송 (3일)

**목표**: 3개 채널로 독립적으로 콘텐츠 발송

**산출물**:
- `app/channels/email.py` — Gmail SMTP 발송
- `app/channels/slack.py` — Slack Webhook 발송
- `app/channels/kakao.py` — 카카오톡 나에게 보내기
- `config/recipients.yaml`
- `tests/test_email.py` + `tests/test_slack.py` + `tests/test_kakao.py`

**TDD 순서**:
1. `test_email.py` → `email.py`
   - SMTP 연결 mock
   - HTML 본문 + 엑셀 첨부 구성 검증
   - 수신자 목록 로딩
   - 발송 실패 시 에러 처리
2. `test_slack.py` → `slack.py`
   - Webhook POST mock
   - Block Kit 메시지 구조 검증
   - 요약 텍스트 포맷 검증
3. `test_kakao.py` → `kakao.py`
   - REST API 호출 mock
   - 텍스트 메시지 구성 검증
   - 토큰 만료 시 에러 처리 (갱신은 Phase 5)

**핵심 설계**:
- 각 채널은 독립 모듈 — 1개 채널 실패해도 나머지 발송 계속
- `ChannelResult` 통일 반환: `{channel, status, error_message}`
- 이메일: `smtplib` + `email.mime` (HTML + 첨부)
- Slack: `requests.post` + Block Kit JSON
- 카카오: `requests.post` + 나에게 보내기 API (수동 토큰)

---

### Phase 4: 파이프라인 통합 + 스케줄링 (2일)

**목표**: 전체 흐름을 하나의 CLI 명령으로 실행 + GitHub Actions 자동화

**산출물**:
- `app/main.py` — CLI 엔트리포인트 (`--run-once`)
- `.github/workflows/daily_alert.yml` — cron 워크플로우
- `tests/test_pipeline.py` — 전체 흐름 통합 테스트

**TDD 순서**:
1. `test_pipeline.py` → `main.py`
   - 전체 파이프라인 mock 통합 테스트
   - 수집 0건 시 리포트/발송 스킵 로직
   - 부분 실패 시 계속 진행 검증
   - SendResult 집계 검증

**핵심 설계**:

파이프라인 실행 순서:
```
1. Collect  — API 수집 → DB 저장
2. Build    — 엑셀 생성 + AI 리포트 생성
3. Dispatch — 3채널 발송 (독립 실행)
4. Log      — 발송 이력 DB 기록
```

CLI:
```bash
python -m app.main --run-once        # 1회 실행
python -m app.main --collect-only    # 수집만
python -m app.main --report-only     # 리포트만 (기존 DB 기반)
```

GitHub Actions:
```yaml
schedule:
  - cron: '30 23 * * *'    # UTC 23:30 = KST 08:30
```

---

### Phase 5: 안정화 + 운영 (2일)

**목표**: 실 운영 가능한 수준의 안정성 확보

**산출물**:
- 카카오 토큰 자동 갱신 로직 (`app/channels/kakao.py` 확장)
- 에러 핸들링 강화 (각 모듈 try/except 정리)
- 로깅 체계 (logging 모듈 통일)
- `CLAUDE.md` — 프로젝트 개발 가이드
- `README.md` — 사용자 가이드

**작업 내용**:
1. 카카오 토큰 자동 갱신
   - Refresh Token으로 Access Token 갱신
   - 갱신된 토큰을 `.env` 또는 DB에 저장
   - Refresh Token 만료(2개월) 경고 로깅
2. 에러 핸들링
   - API 타임아웃, 네트워크 에러 분류
   - 채널별 독립 에러 처리 재확인
   - 전체 실패 시 알림 (Slack에 에러 메시지 발송)
3. 로깅
   - `logging` 모듈 통일 설정
   - 수집 건수, 발송 결과 요약 INFO 로그
   - 에러 시 상세 스택 트레이스 ERROR 로그
4. 문서화
   - CLAUDE.md, README.md 작성

---

## 4. 테스트 전략

### 4.1 테스트 구분

```ini
# pytest.ini
[pytest]
testpaths = tests
asyncio_mode = auto
markers =
    integration: 실제 외부 API를 호출하는 통합 테스트
```

| 구분 | 실행 명령 | 용도 |
|------|-----------|------|
| **단위 테스트** | `pytest tests/ -v` | CI + 로컬, mock 기반 |
| **통합 테스트** | `pytest tests/ -v -m integration` | 로컬에서 수동, 실제 API |
| **단위만** | `pytest tests/ -v -m "not integration"` | CI에서 기본 실행 |

### 4.2 Phase별 테스트 파일

| Phase | 테스트 파일 | 주요 검증 항목 |
|-------|------------|---------------|
| 0 | (스크립트, 테스트 없음) | API 응답 구조 확인 |
| 1 | `test_config.py`, `test_db.py`, `test_collector.py` | 설정 로딩, DB CRUD, 수집 로직 |
| 2 | `test_excel.py`, `test_report.py` | 엑셀 시트/서식, 리포트 생성/분량 |
| 3 | `test_email.py`, `test_slack.py`, `test_kakao.py` | 채널별 발송 로직, 메시지 구조 |
| 4 | `test_pipeline.py` | 전체 흐름, 부분 실패 처리 |
| 5 | (기존 테스트 보강) | 토큰 갱신, 에러 시나리오 |

### 4.3 공통 Fixture (`conftest.py`)

- `tmp_db`: 임시 SQLite DB (테스트별 격리)
- `mock_openai_client`: mock OpenAI 클라이언트
- `sample_announcements`: 테스트용 분양 공고 데이터
- `mock_api_response`: 공공데이터포털 mock 응답

---

## 5. 리스크 관리

| 리스크 | 영향 | 대응 |
|--------|------|------|
| API 응답 구조가 예상과 다름 | Phase 1 지연 | Phase 0에서 사전 확인, SPEC 역갱신 |
| 인증키 인코딩/디코딩 문제 | API 호출 실패 | URL 디코딩 처리 로직 포함 |
| Google Workspace SMTP 정책 변경 | 이메일 발송 불가 | 앱 비밀번호 방식 유지, 대안으로 Resend |
| 카카오 토큰 만료 | 카톡 발송 중단 | Phase 5에서 자동 갱신 구현 |
| GitHub Actions 실행 시간 지연 | 08:30 정시 발송 불가 | cron은 ±5분 지연 가능, 허용 범위 |
| 공공데이터 API 점검/장애 | 수집 실패 | 재시도 3회 + 이전 데이터 유지 + Slack 에러 알림 |

---

## 6. 의존성 목록 (`requirements.txt` 예상)

```
# Core
httpx>=0.27
sqlalchemy>=2.0
openpyxl>=3.1
openai>=1.0
python-dotenv>=1.0
pyyaml>=6.0
requests>=2.31

# Testing
pytest>=8.0
pytest-asyncio>=0.23
pytest-cov>=5.0
```
