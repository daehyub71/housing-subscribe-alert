# TASK.md — Housing Subscribe Alert

> 작성일: 2026-03-20
> 기반: [SPEC.md](SPEC.md) / [PLAN.md](PLAN.md)
> 규칙: 각 태스크 완료 시 `[x]`로 체크 + 완료 일시 기록

---

## Phase 0: API 탐색 (1일)

> 목표: 공공데이터포털 API 실제 호출 → 응답 구조 확인 → DB 모델 설계 근거 확보
> 완료 조건: API 응답 필드 매핑표 확정, SPEC 역갱신 완료

- [x] 0-1. 프로젝트 초기 설정 ✅ 2026-03-20
  - [x] `requirements.txt` 생성 (httpx, python-dotenv 최소)
  - [x] `.env.example` 생성 (DATA_GO_KR_SERVICE_KEY)
  - [x] `.env` 설정 (실제 인증키)
  - [x] `.gitignore` 생성 (.env, __pycache__, venv/, output/, *.db)
  - [x] `venv` 생성 + 의존성 설치
- [x] 0-2. Swagger 문서 분석 ✅ 2026-03-20
  - [x] Swagger API docs 접속 및 분석
  - [x] 사용 가능한 엔드포인트 10개 확인 (Detail 5개 + Model 5개)
  - [x] 각 엔드포인트의 파라미터/응답 구조 기록
- [x] 0-3. API 탐색 스크립트 작성 ✅ 2026-03-20
  - [x] `scripts/explore_api.py` 생성
  - [x] 인증키 로딩 (.env) + URL 디코딩 처리
  - [x] 6개 엔드포인트 실제 호출 성공
  - [x] 응답 JSON 구조 출력 (필드명, 타입, 샘플 값)
  - [x] 페이지네이션 동작 확인 (page, perPage)
- [x] 0-4. 응답 필드 매핑 ✅ 2026-03-20
  - [x] API 필드명 → DB 컬럼명 매핑표 확정
  - [x] 추가 필드 발견: PARCPRC_ULS_AT(분양가상한제), SPECLT_RDN_EARTH_AT(투기과열), PBLANC_URL(공고링크)
  - [x] 날짜 형식 불일치 발견: YYYY-MM-DD vs YYYYMMDD 혼재
  - [x] 필드명 불일치 발견: HOUSE_DTL_SECD vs HOUSE_DETAIL_SECD
  - [x] SPEC.md 데이터 모델 + API 섹션 역갱신 완료

> Phase 0 완료일: 2026-03-20

---

## Phase 1: 데이터 수집 기반 (3일)

> 목표: API → SQLite DB 안정적 수집 파이프라인 완성
> 완료 조건: `pytest tests/ -v -m "not integration"` 전체 통과, 실제 API 수집 1회 성공

- [x] 1-1. 설정 모듈 (TDD) ✅ 2026-03-20
  - [x] `tests/test_config.py` 작성 (Red) — 8 tests
  - [x] `app/utils/config.py` 구현 (Green) — 8 passed
  - [x] 리팩토링 완료
- [x] 1-2. DB 모델 (TDD) ✅ 2026-03-20
  - [x] `tests/test_db.py` 작성 (Red) — 8 tests
  - [x] `app/db/models.py` + `app/db/database.py` 구현 (Green) — 8 passed
  - [x] `tests/conftest.py` — 공통 fixture (tmp_db, sample_data)
- [x] 1-3. 수집기 (TDD) ✅ 2026-03-20
  - [x] `tests/test_collector.py` 작성 (Red) — 13 tests
  - [x] `app/collectors/housing.py` 구현 (Green) — 13 passed
  - [x] 날짜 정규화 (YYYYMMDD → YYYY-MM-DD), 필드명 변형 대응
- [x] 1-4. 설정 파일 생성 ✅ 2026-03-20
  - [x] `config/settings.yaml`, `config/recipients.yaml` 작성
  - [x] `pytest.ini` 작성 (markers: integration)
  - [x] `requirements.txt` 전체 의존성 업데이트
- [x] 1-5. 통합 테스트 ✅ 2026-03-20
  - [x] `tests/test_collector_integration.py` — 실제 API 호출 1 passed (22.5s)
  - [x] 전체 테스트: 29 passed (단위) + 1 passed (통합)

> Phase 1 완료일: 2026-03-20

---

## Phase 2: 엑셀 생성 + AI 리포트 (3일)

> 목표: DB 데이터 → 엑셀 파일 + AI 분석 리포트(6,000자) 생성
> 완료 조건: 엑셀 3시트 정상 생성, 리포트 HTML+텍스트 생성, 전체 테스트 통과

- [x] 2-1. 엑셀 생성기 (TDD) ✅ 2026-03-20
  - [x] `tests/test_excel.py` 작성 (Red) — 9 tests
  - [x] `app/services/excel.py` 구현 (Green) — 9 passed
  - [x] 3시트(신규/접수중/마감임박), 빨간 강조, 헤더 고정, 자동 열너비
- [x] 2-2. AI 리포트 생성기 (TDD) ✅ 2026-03-20
  - [x] `tests/test_report.py` 작성 (Red) — 8 tests
  - [x] `prompts/report.txt` 작성 (6,000자 이내 리포트 프롬프트)
  - [x] `app/services/report.py` 구현 (Green) — 8 passed
  - [x] HTML + 텍스트 동시 생성, LLM 실패 시 fallback
- [x] 2-3. 통합 확인 ✅ 2026-03-20
  - [x] 전체 단위 테스트: 46 passed

> Phase 2 완료일: 2026-03-20

---

## Phase 3: 멀티채널 발송 (3일)

> 목표: 이메일/Slack/카카오톡 3개 채널 독립 발송
> 완료 조건: 3개 채널 각각 mock 테스트 통과, 실제 발송 1회 성공

- [x] 3-1. Gmail SMTP 발송 (TDD) ✅ 2026-03-20
  - [x] `tests/test_email.py` 작성 — 5 tests
  - [x] `app/channels/email.py` 구현 — 5 passed
  - [x] 디자인 샘플 기반 HTML 템플릿 적용 (Hero + 뱃지 + 다크 푸터)
- [x] 3-2. Slack Webhook 발송 (TDD) ✅ 2026-03-20
  - [x] `tests/test_slack.py` 작성 — 4 tests
  - [x] `app/channels/slack.py` 구현 — 4 passed
  - [x] 디자인 샘플 기반 Block Kit (fields + 긴급안내 + 하이라이트 + 액션버튼 + context)
- [x] 3-3. 카카오톡 나에게 보내기 (TDD) ✅ 2026-03-20
  - [x] `tests/test_kakao.py` 작성 — 5 tests
  - [x] `app/channels/kakao.py` 구현 — 5 passed
  - [x] 디자인 샘플 기반 알림톡 스타일 (현황 + 긴급 + 주요단지 + 버튼)
- [x] 3-4. 채널 통합 테스트 ✅ 2026-03-20
  - [x] `@pytest.mark.integration` 실제 이메일 발송 — passed (2명 수신 확인)
  - [x] `@pytest.mark.integration` 실제 Slack 발송 — passed
  - [ ] `@pytest.mark.integration` 실제 카카오 발송 — 보류 (Redirect URI 등록 이슈)
- [x] 3-5. 이메일 디자인 개선 ✅ 2026-03-20
  - [x] inline style 전면 적용 (네이버 메일 `<style>` 태그 제거 대응)
  - [x] `<table>` 기반 레이아웃으로 이메일 호환성 확보
  - [x] `<strong>` 색상 빨간색→파란색 변경
  - [x] 수도권(서울/경기/인천) 중심 분석 프롬프트 수정
  - [x] xlsx 첨부 MIME 타입 + RFC 2231 한글 파일명 인코딩 수정
  - [x] `recipients.yaml` 복수 수신자(네이버+지메일) 등록

> Phase 3 완료일: 2026-03-20

---

## Phase 4: 파이프라인 통합 + 스케줄링 (2일)

> 목표: CLI 한 줄로 전체 흐름 실행 + GitHub Actions 자동화
> 완료 조건: `python -m app.main --run-once` 정상 동작, GitHub Actions 워크플로우 커밋

- [x] 4-1. CLI 엔트리포인트 (TDD) ✅ 2026-03-20
  - [x] `tests/test_pipeline.py` 작성 — 3 tests
  - [x] `app/main.py` 구현 — 3 passed
  - [x] 전체 파이프라인 mock, 수집 0건 스킵, 채널 부분 실패 처리
- [x] 4-2. GitHub Actions 설정 ✅ 2026-03-20
  - [x] `.github/workflows/daily_alert.yml` 작성
  - [x] cron 08:30 KST, Python 3.11, pip cache, Secrets, artifact 업로드, workflow_dispatch
- [x] 4-3. 전체 통합 실행 ✅ 2026-03-20
  - [x] `python -m app.main --run-once` 로컬 실행 성공
  - [x] 수집 4,174건 → 엑셀 생성 → GPT 리포트 → 이메일 2명 success → Slack success → 카카오 skipped
  - [x] `send_logs` 테이블 이력 기록 확인
  - [x] 네이버 메일 + Gmail 양쪽 디자인 정상 렌더링 확인
  - [x] xlsx 첨부파일 정상 다운로드 확인

> Phase 4 완료일: 2026-03-20

---

## Phase 5: 안정화 + 운영 (2일)

> 목표: 실 운영 가능 수준 안정화
> 완료 조건: 에러 시 Slack 알림, README 완성, 전체 테스트 통과

- ~~5-1. 카카오 토큰 자동 갱신 — 제외 (카카오 Redirect URI 이슈로 보류)~~
- [x] 5-2. 에러 핸들링 강화 ✅ 2026-03-20
  - [x] 수집 실패 시 Slack 에러 알림 발송 (`_send_slack_error()`)
  - [x] 각 단계별 try/except + `exc_info=True` 스택 트레이스
  - [x] 전체 실패 vs 부분 실패 구분 (수집 실패→전체 중단, 채널 실패→나머지 계속)
  - [x] 리포트 생성 실패 시 fallback 리포트 사용
- [x] 5-3. 로깅 체계 ✅ 2026-03-20
  - [x] `_setup_logging()` 통일 설정 (포맷 + 날짜)
  - [x] 수집 건수 INFO, 에러 WARNING/ERROR
  - [x] 파이프라인 완료 시 요약 로그 (성공/실패/스킵 건수)
- [x] 5-4. 문서화 ✅ 2026-03-20
  - [x] `CLAUDE.md` 작성 (개발 가이드)
  - [x] `README.md` 작성 (사용자 가이드)
  - [x] `.env.example` 최종 확인
- [ ] 5-5. 운영 검증
  - [ ] GitHub Actions 수동 실행 1회 성공
  - [ ] 3일간 자동 실행 모니터링
  - [x] 전체 테스트 최종 통과 확인 — 63 passed

> Phase 5 완료일: 2026-03-20 (운영 검증 제외)

---

## 테스트 실행 명령

```bash
# 단위 테스트 (CI용)
pytest tests/ -v -m "not integration"

# 통합 테스트 포함 (로컬 수동)
pytest tests/ -v -m integration

# 전체 테스트
pytest tests/ -v

# 커버리지
pytest tests/ -v --cov=app --cov-report=term-missing
```

---

## 진행 상태 요약

| Phase | 상태 | 시작일 | 완료일 |
|-------|------|--------|--------|
| 0. API 탐색 | `[x]` 완료 | 2026-03-20 | 2026-03-20 |
| 1. 데이터 수집 기반 | `[x]` 완료 | 2026-03-20 | 2026-03-20 |
| 2. 엑셀 + AI 리포트 | `[x]` 완료 | 2026-03-20 | 2026-03-20 |
| 3. 멀티채널 발송 | `[x]` 완료 | 2026-03-20 | 2026-03-20 |
| 4. 파이프라인 통합 | `[x]` 완료 | 2026-03-20 | 2026-03-20 |
| 5. 안정화 + 운영 | `[x]` 완료 | 2026-03-20 | 2026-03-20 |
