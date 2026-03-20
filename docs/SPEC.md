# SPEC.md — Housing Subscribe Alert

> 작성일: 2026-03-20
> 상태: 확정

## 1. 프로젝트 개요

### 1.1 목적

청약홈(applyhome.co.kr)의 APT 분양 정보를 매일 자동으로 수집하여, 엑셀 파일 + AI 분석 리포트를 멀티채널(이메일·Slack·카카오톡)로 발송하는 무료 뉴스레터 서비스

### 1.2 배경

- 사무실 직원들이 매일 청약홈에 접속하여 분양 정보를 수동 확인하는 비효율 발생
- 분양 일정, 접수 마감일 등 놓치기 쉬운 정보를 자동으로 정리하여 전달할 필요

### 1.3 핵심 가치

- **자동화**: 매일 08:30 KST 자동 수집·분석·발송
- **다채널**: 이메일 + Slack + 카카오톡으로 동시 전달
- **인사이트**: 단순 데이터 전달이 아닌 AI 분석 리포트 제공
- **무료**: 모든 인프라를 무료 티어로 운영

---

## 2. 기능 요구사항

### 2.1 데이터 수집

| 항목 | 상세 |
|------|------|
| **데이터 소스** | 공공데이터포털 API (`data.go.kr`) — "한국부동산원_청약홈 분양정보" |
| **수집 대상** | APT 분양 (민간 + 공공) |
| **수집 데이터** | 단지명, 지역(시/도, 시/군/구), 공급세대수, 분양가, 청약 일정(접수 시작·종료, 당첨 발표, 계약일), 공급유형(특별공급/1순위/2순위), 건설업체, 문의처 |
| **수집 주기** | 매일 1회 (GitHub Actions cron) |
| **데이터 저장** | SQLite DB에 누적 저장 (중복 방지: 단지명+공고번호 기준) |

### 2.2 엑셀 파일 생성

| 항목 | 상세 |
|------|------|
| **파일 형식** | `.xlsx` (openpyxl) |
| **시트 구성** | 시트 1: 신규 공고 / 시트 2: 접수 중 / 시트 3: 마감 임박 (D-3 이내) |
| **컬럼** | 단지명, 지역, 공급유형, 전용면적, 공급세대수, 분양가, 접수시작일, 접수종료일, 당첨발표일, 상태(신규/접수중/마감임박) |
| **서식** | 마감 임박 행 빨간 강조, 헤더 고정, 자동 열 너비 |
| **파일명** | `청약정보_{YYYY-MM-DD}.xlsx` |

### 2.3 AI 분석 리포트

| 항목 | 상세 |
|------|------|
| **LLM** | GPT-4o-mini (OpenAI API) |
| **분량** | 6,000자 이내 |
| **구조** | 오늘의 요약 → 신규 공고 분석 → 마감 임박 안내 → 지역별/분양가 비교 → 청약 전략 팁 → 주목 단지 하이라이트 |
| **톤** | 친근하지만 신뢰감 있는 뉴스레터 톤 |
| **금지사항** | 투자 권유, 확정적 시세 전망 금지 |
| **출력** | HTML 형식 (이메일 본문 삽입용) + 텍스트 버전 (Slack/카카오톡용) |

### 2.4 멀티채널 발송

#### 2.4.1 이메일 (Gmail SMTP)

| 항목 | 상세 |
|------|------|
| **발송 방식** | Gmail SMTP (앱 비밀번호) |
| **수신자** | 고정 수신자 목록 (config 파일에 정의) |
| **본문** | HTML 형식 AI 분석 리포트 |
| **첨부** | 엑셀 파일 (`.xlsx`) |
| **제목** | `[청약알리미] {YYYY-MM-DD} 오늘의 분양 정보 (신규 N건, 마감임박 N건)` |

#### 2.4.2 Slack (Incoming Webhook)

| 항목 | 상세 |
|------|------|
| **발송 방식** | Incoming Webhook URL |
| **콘텐츠** | 텍스트 요약 버전 (Block Kit 메시지) |
| **포함 정보** | 오늘 요약 + 마감 임박 목록 + 엑셀 다운로드 링크 (GitHub Artifact 또는 별도 저장) |

#### 2.4.3 카카오톡 (나에게 보내기)

| 항목 | 상세 |
|------|------|
| **발송 방식** | 카카오톡 REST API — "나에게 보내기" |
| **인증** | Kakao OAuth2 (토큰 갱신 필요) |
| **콘텐츠** | 텍스트 요약 (오늘 요약 + 마감 임박 목록) |
| **용도** | 본인 확인용 알림 |

### 2.5 스케줄링

| 항목 | 상세 |
|------|------|
| **실행 환경** | GitHub Actions |
| **스케줄** | 매일 08:30 KST (UTC 23:30 전일) |
| **수동 실행** | GitHub Actions "Run workflow" 버튼 |
| **실패 시** | GitHub Actions 알림 + 에러 로그 |

---

## 3. 비기능 요구사항

| 항목 | 요구사항 |
|------|----------|
| **비용** | 전 구간 무료 (OpenAI API 비용만 발생, 월 $1 미만 예상) |
| **안정성** | API 실패 시 3회 재시도, 채널별 독립 발송 (1개 실패해도 나머지 발송) |
| **보안** | API 키/토큰은 GitHub Secrets로 관리, 코드에 하드코딩 금지 |
| **데이터 보존** | SQLite DB에 최소 90일 이력 유지 |
| **로깅** | 수집 건수, 발송 성공/실패 건수 기록 |
| **인코딩** | 한글 처리: UTF-8 기준 |

---

## 4. 기술 스택

| 분류 | 기술 |
|------|------|
| 언어 | Python 3.11+ |
| 데이터 수집 | httpx (공공데이터포털 REST API) |
| 데이터베이스 | SQLite + SQLAlchemy ORM |
| 엑셀 생성 | openpyxl |
| LLM | GPT-4o-mini (OpenAI API) |
| 이메일 | smtplib + email.mime (Gmail SMTP) |
| Slack | requests (Incoming Webhook POST) |
| 카카오톡 | requests (Kakao REST API) |
| 스케줄링 | GitHub Actions (cron) |
| 테스트 | pytest + pytest-asyncio |
| 설정 관리 | python-dotenv + YAML |

---

## 5. 데이터 모델

### 5.1 DB 테이블

```sql
-- 분양 공고 정보 (API 필드 매핑 기준)
housing_announcements:
    id                  INTEGER PRIMARY KEY AUTOINCREMENT
    house_manage_no     VARCHAR(20)             -- HOUSE_MANAGE_NO (주택관리번호)
    pblanc_no           VARCHAR(20)             -- PBLANC_NO (공고번호)
    house_nm            VARCHAR(200)            -- HOUSE_NM (단지명)
    house_secd          VARCHAR(10)             -- HOUSE_SECD (주택구분코드: 01=APT, 04=무순위 등)
    house_secd_nm       VARCHAR(50)             -- HOUSE_SECD_NM (주택구분명)
    house_dtl_secd      VARCHAR(10)             -- HOUSE_DTL_SECD (상세구분: 01=민영, 03=국민)
    house_dtl_secd_nm   VARCHAR(50)             -- HOUSE_DTL_SECD_NM (상세구분명)
    subscrpt_area_code  VARCHAR(10)             -- SUBSCRPT_AREA_CODE (지역코드)
    subscrpt_area_nm    VARCHAR(50)             -- SUBSCRPT_AREA_CODE_NM (지역명: 서울, 경기 등)
    hssply_adres        VARCHAR(500)            -- HSSPLY_ADRES (공급주소)
    hssply_zip          VARCHAR(10)             -- HSSPLY_ZIP (우편번호)
    tot_suply_hshldco   INTEGER                 -- TOT_SUPLY_HSHLDCO (총 공급세대수)
    rcrit_pblanc_de     VARCHAR(10)             -- RCRIT_PBLANC_DE (모집공고일)
    rcept_bgnde         VARCHAR(10)             -- RCEPT_BGNDE (접수시작일)
    rcept_endde         VARCHAR(10)             -- RCEPT_ENDDE (접수종료일)
    spsply_rcept_bgnde  VARCHAR(10)             -- SPSPLY_RCEPT_BGNDE (특별공급 접수시작)
    spsply_rcept_endde  VARCHAR(10)             -- SPSPLY_RCEPT_ENDDE (특별공급 접수종료)
    przwner_presnatn_de VARCHAR(10)             -- PRZWNER_PRESNATN_DE (당첨자발표일)
    cntrct_cncls_bgnde  VARCHAR(10)             -- CNTRCT_CNCLS_BGNDE (계약시작일)
    cntrct_cncls_endde  VARCHAR(10)             -- CNTRCT_CNCLS_ENDDE (계약종료일)
    mvn_prearnge_ym     VARCHAR(10)             -- MVN_PREARNGE_YM (입주예정월)
    cnstrct_entrps_nm   VARCHAR(200)            -- CNSTRCT_ENTRPS_NM (시공사)
    bsns_mby_nm         VARCHAR(200)            -- BSNS_MBY_NM (사업주체)
    mdhs_telno          VARCHAR(50)             -- MDHS_TELNO (문의처)
    hmpg_adres          VARCHAR(500)            -- HMPG_ADRES (홈페이지)
    pblanc_url          VARCHAR(500)            -- PBLANC_URL (청약홈 공고 링크)
    parcprc_uls_at      VARCHAR(5)              -- PARCPRC_ULS_AT (분양가상한제 Y/N)
    speclt_rdn_earth_at VARCHAR(5)              -- SPECLT_RDN_EARTH_AT (투기과열지구 Y/N)
    api_endpoint        VARCHAR(100)            -- 수집 엔드포인트 구분
    raw_data            TEXT                    -- 원본 API 응답 (JSON)
    status              VARCHAR(20)             -- 신규/접수중/마감임박/마감 (계산 필드)
    created_at          DATETIME DEFAULT NOW
    updated_at          DATETIME DEFAULT NOW
    UNIQUE(house_manage_no, pblanc_no)          -- 중복 방지 복합키

-- 발송 이력
send_logs:
    id              INTEGER PRIMARY KEY AUTOINCREMENT
    send_date       DATE                    -- 발송일
    channel         VARCHAR(20)             -- email / slack / kakao
    status          VARCHAR(20)             -- success / failure
    recipient_count INTEGER                 -- 수신자 수
    new_count       INTEGER                 -- 신규 공고 수
    closing_count   INTEGER                 -- 마감 임박 수
    error_message   TEXT                    -- 에러 메시지 (실패 시)
    created_at      DATETIME DEFAULT NOW

-- 일간 리포트 캐시
daily_reports:
    id              INTEGER PRIMARY KEY AUTOINCREMENT
    report_date     DATE UNIQUE             -- 리포트 날짜
    html_content    TEXT                    -- HTML 버전
    text_content    TEXT                    -- 텍스트 버전
    excel_path      VARCHAR(500)            -- 엑셀 파일 경로
    created_at      DATETIME DEFAULT NOW
```

### 5.2 Pydantic 모델

```python
class HousingAnnouncement(BaseModel):
    house_manage_no: str            # 주택관리번호
    pblanc_no: str                  # 공고번호
    house_nm: str                   # 단지명
    house_secd_nm: str              # 주택구분 (APT, 무순위 등)
    house_dtl_secd_nm: str | None   # 상세구분 (민영, 국민 등)
    subscrpt_area_nm: str           # 지역명
    hssply_adres: str | None        # 공급주소
    tot_suply_hshldco: int          # 총 공급세대수
    rcrit_pblanc_de: date | None    # 모집공고일
    rcept_bgnde: date | None        # 접수시작일
    rcept_endde: date | None        # 접수종료일
    przwner_presnatn_de: date | None  # 당첨자발표일
    cntrct_cncls_bgnde: date | None   # 계약시작일
    cntrct_cncls_endde: date | None   # 계약종료일
    mvn_prearnge_ym: str | None     # 입주예정월 (YYYYMM)
    cnstrct_entrps_nm: str | None   # 시공사
    mdhs_telno: str | None          # 문의처
    pblanc_url: str | None          # 청약홈 공고 링크
    parcprc_uls_at: str | None      # 분양가상한제 (Y/N)
    status: str                     # 신규 | 접수중 | 마감임박 | 마감 (계산)

class DailyReport(BaseModel):
    report_date: date
    new_announcements: list[HousingAnnouncement]
    active_announcements: list[HousingAnnouncement]
    closing_soon: list[HousingAnnouncement]     # D-3 이내
    html_content: str
    text_content: str
    excel_path: str

class SendResult(BaseModel):
    channel: str                # email | slack | kakao
    status: str                 # success | failure
    recipient_count: int
    error_message: str | None
```

---

## 6. API 인터페이스

### 6.1 공공데이터포털 API — 청약홈 분양정보 조회 서비스

```
Base URL: https://api.odcloud.kr/api
Swagger: https://infuser.odcloud.kr/api/stages/37000/api-docs?1643022751478
데이터 포맷: JSON + XML
```

> 한국부동산원 '청약홈'에서 제공하는 분양정보 조회 서비스
> APT(민간사전청약 및 신혼희망타운 포함), 오피스텔/도시형/민간임대/생활숙박시설,
> APT 무순위/잔여세대, 공공지원 민간임대, 임의공급의 분양정보 데이터 제공
>
> 기술문서: https://www.reb.or.kr/reb/na/ntt/selectNttInfo.do?mi=10251&bbsId=1268&nttSn=79889

**사용 엔드포인트** (Phase 0 API 탐색 결과, 2026-03-20 확인):

| 엔드포인트 | 용도 | 데이터 건수 |
|-----------|------|-----------|
| `getAPTLttotPblancDetail` | APT 분양 상세 (핵심) | 2,677건 |
| `getAPTLttotPblancMdl` | APT 주택형별 (면적, 분양가) | 13,608건 |
| `getRemndrLttotPblancDetail` | 무순위/잔여세대 | 1,497건 |
| `getUrbtyOfctlLttotPblancDetail` | 오피스텔/도시형 (참고) | 561건 |

**공통 파라미터**: `page`, `perPage`, `returnType=JSON`, `serviceKey`
**필터링**: `cond[FIELD::OPERATOR]` 형식 (예: `cond[RCRIT_PBLANC_DE::GTE]=2026-03-01`)
**페이지네이션**: `page`(1부터), `perPage`(기본 10, 최대 1000)

**주의사항** (Phase 0 발견):
- 날짜 형식 불일치: APT는 `YYYY-MM-DD`, 공공임대/임의공급은 `YYYYMMDD` → 파싱 시 양쪽 모두 처리
- 필드명 불일치: APT `HOUSE_DTL_SECD` vs 공공임대 `HOUSE_DETAIL_SECD` → 엔드포인트별 매핑 필요
- `LTTOT_TOP_AMOUNT` (분양가): 만원 단위 문자열 (예: `"43300"` = 4억 3,300만원)

### 6.2 Kakao "나에게 보내기" API

```
POST https://kapi.kakao.com/v2/api/talk/memo/default/send
Headers:
    Authorization: Bearer {access_token}
Body:
    template_object: {
        object_type: "text",
        text: "오늘의 청약 요약...",
        link: { web_url: "...", mobile_web_url: "..." }
    }
```

### 6.3 Slack Incoming Webhook

```
POST {SLACK_WEBHOOK_URL}
Body:
    { "blocks": [...] }    -- Block Kit 형식
```

---

## 7. 설정 파일 구조

### 7.1 `.env`

```bash
# OpenAI
OPENAI_API_KEY=your-key

# 공공데이터포털
DATA_GO_KR_SERVICE_KEY=your-service-key

# Gmail SMTP
GMAIL_ADDRESS=your-email@gmail.com
GMAIL_APP_PASSWORD=your-app-password

# Slack
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/xxx/yyy/zzz

# Kakao
KAKAO_REST_API_KEY=your-kakao-rest-key
KAKAO_ACCESS_TOKEN=your-kakao-access-token
KAKAO_REFRESH_TOKEN=your-kakao-refresh-token
```

### 7.2 `config/recipients.yaml`

```yaml
email:
  - name: 홍길동
    address: hong@example.com
  - name: 김철수
    address: kim@example.com

slack:
  channel: "#housing-alert"
  mention: "@here"

kakao:
  enabled: true    # 나에게 보내기 활성화
```

### 7.3 `config/settings.yaml`

```yaml
schedule:
  hour: 8
  minute: 30
  timezone: Asia/Seoul

collection:
  api_timeout_sec: 30
  retry_count: 3
  closing_soon_days: 3    # 마감 임박 기준 일수

report:
  max_chars: 6000
  model: gpt-4o-mini
  temperature: 0.7

excel:
  sheets:
    - name: 신규 공고
      filter: new
    - name: 접수 중
      filter: active
    - name: 마감 임박
      filter: closing_soon
```

---

## 8. 프로젝트 디렉토리 구조 (예상)

```
housing-subscribe-alert/
├── app/
│   ├── collectors/          # 공공데이터포털 API 수집
│   ├── services/            # 엑셀 생성, AI 리포트 생성
│   ├── channels/            # 이메일, Slack, 카카오톡 발송
│   ├── db/                  # SQLAlchemy 모델
│   ├── utils/               # 설정 로더, 로깅
│   └── main.py              # CLI 엔트리포인트
├── config/
│   ├── recipients.yaml
│   └── settings.yaml
├── prompts/                 # AI 리포트 프롬프트 템플릿
├── tests/                   # pytest 테스트
├── output/                  # 생성된 엑셀/리포트 (날짜별)
├── docs/
│   ├── SPEC.md             # ← 이 파일
│   ├── PLAN.md
│   └── TASK.md
├── .github/workflows/
│   └── daily_alert.yml
├── .env.example
├── requirements.txt
└── pytest.ini
```

---

## 9. 제약 조건

1. **공공데이터포털 API 호출 한도**: 일 40,000건 (개발계정, 자동승인) — 충분
2. **Gmail SMTP**: 일 500건 발송 한도 — 고정 수신자 소규모이므로 충분
3. **카카오톡 나에게 보내기**: 본인 계정만 발송 가능, 타인 발송 불가
4. **카카오 토큰 갱신**: Access Token 유효기간 6시간, Refresh Token 2개월 — 자동 갱신 로직 필요
5. **GitHub Actions**: 무료 계정 월 2,000분 — 일 1회 실행이면 월 ~150분으로 충분
6. **OpenAI API 비용**: GPT-4o-mini 기준 일 1회 6,000자 리포트 ≈ 월 $0.5 미만

---

## 10. 용어 정의

| 용어 | 정의 |
|------|------|
| 분양 | 새로 지은 아파트를 일반에게 판매하는 것 |
| 청약 | 분양 아파트를 받기 위한 신청 행위 |
| 특별공급 (특공) | 신혼부부, 다자녀, 생애최초 등 우선 배정 |
| 일반분양 | 1순위/2순위 청약을 통한 일반 배정 |
| 마감 임박 | 접수 종료일까지 3일 이내인 공고 |
| D-N | 마감까지 남은 일수 (D-3 = 3일 남음) |
