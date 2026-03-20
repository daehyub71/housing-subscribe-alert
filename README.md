# housing-subscribe-alert

청약홈 APT 분양 정보를 매일 자동 수집하여 **엑셀 파일 + AI 분석 리포트**를 이메일·Slack으로 발송하는 무료 뉴스레터 서비스

## 주요 기능

- **자동 수집**: 공공데이터포털 API로 APT 분양 + 무순위 공고 수집 (4,000건+)
- **엑셀 생성**: 신규/접수중/마감임박 3시트 구성, 마감임박 빨간 강조
- **AI 분석 리포트**: GPT-4o-mini로 수도권 중심 청약 분석 (6,000자 이내)
- **멀티채널 발송**: Gmail + Slack 동시 발송 (카카오톡 추후 지원)
- **자동 스케줄링**: GitHub Actions 매일 08:30 KST 자동 실행

## 설치

```bash
git clone https://github.com/your-username/housing-subscribe-alert.git
cd housing-subscribe-alert
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac
pip install -r requirements.txt
cp .env.example .env         # API 키 설정
```

### 환경 변수 설정 (.env)

```bash
# 공공데이터포털 (필수)
DATA_GO_KR_SERVICE_KEY=your-service-key

# OpenAI (필수)
OPENAI_API_KEY=your-openai-api-key

# Gmail SMTP (필수)
GMAIL_ADDRESS=your-email@gmail.com
GMAIL_APP_PASSWORD=your-app-password

# Slack (선택)
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/xxx/yyy/zzz
```

### 수신자 설정 (config/recipients.yaml)

```yaml
email:
  - name: 홍길동
    address: hong@example.com
  - name: 김철수
    address: kim@example.com

slack:
  channel: "#housing-alert"
```

## 사용법

### CLI 실행

```bash
# 1회 실행 (수집 → 엑셀 → 리포트 → 발송)
python -m app.main --run-once
```

### GitHub Actions (자동 실행)

`.github/workflows/daily_alert.yml`이 매일 KST 08:30에 자동 실행됩니다.

**GitHub Secrets 등록 필요:**
- `DATA_GO_KR_SERVICE_KEY`
- `OPENAI_API_KEY`
- `GMAIL_ADDRESS`
- `GMAIL_APP_PASSWORD`
- `SLACK_WEBHOOK_URL`

수동 실행: Actions 탭 → "Daily Housing Alert" → "Run workflow"

## 프로젝트 구조

```
housing-subscribe-alert/
├── app/
│   ├── collectors/housing.py    # 공공데이터포털 API 수집기
│   ├── services/
│   │   ├── excel.py            # 엑셀 파일 생성
│   │   └── report.py           # AI 분석 리포트 생성
│   ├── channels/
│   │   ├── email.py            # Gmail SMTP 발송
│   │   ├── slack.py            # Slack Webhook 발송
│   │   └── kakao.py            # 카카오톡 (보류)
│   ├── db/                     # SQLAlchemy + SQLite
│   ├── utils/config.py         # 설정 로더
│   └── main.py                 # CLI 엔트리포인트
├── config/
│   ├── settings.yaml           # 수집/리포트 설정
│   └── recipients.yaml         # 수신자 목록
├── prompts/report.txt          # AI 리포트 프롬프트
├── tests/                      # pytest (63 tests)
├── docs/
│   ├── SPEC.md                 # 명세서
│   ├── PLAN.md                 # 개발 계획서
│   └── TASK.md                 # 작업 체크리스트
├── .github/workflows/
│   └── daily_alert.yml         # GitHub Actions
└── output/                     # 생성된 엑셀/리포트
```

## 파이프라인

```
수집 → 엑셀 생성 → AI 리포트 → 이메일 발송 → Slack 발송 → 이력 저장
                                     ↓
                               (에러 시 Slack 알림)
```

## 기술 스택

| 분류 | 기술 |
|------|------|
| 데이터 수집 | httpx + 공공데이터포털 API |
| 데이터베이스 | SQLite + SQLAlchemy |
| 엑셀 | openpyxl |
| AI | GPT-4o-mini (OpenAI API) |
| 이메일 | Gmail SMTP (smtplib) |
| Slack | Incoming Webhook |
| 스케줄링 | GitHub Actions |
| 테스트 | pytest (63 단위 + 4 통합) |

## 테스트

```bash
# 단위 테스트
pytest tests/ -v -m "not integration"

# 통합 테스트 (실제 API + 발송)
pytest tests/ -v -m integration

# 전체
pytest tests/ -v
```

## 출력 예시

```
output/2026-03-20/
├── 청약정보_2026-03-20.xlsx    # 엑셀 (신규/접수중/마감임박 3시트)
└── (이메일 + Slack으로 AI 리포트 발송)
```

## 라이선스

MIT
