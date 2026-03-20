# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Summary

청약홈 APT 분양 정보를 매일 자동 수집하여 엑셀 + AI 분석 리포트를 이메일·Slack으로 발송하는 뉴스레터 서비스.

## Commands

```bash
# 가상환경 활성화 (Windows)
venv\Scripts\activate

# 1회 파이프라인 실행 (수집 → 엑셀 → GPT 리포트 → 발송)
PYTHONIOENCODING=utf-8 python -m app.main --run-once

# 단위 테스트 (63 tests)
pytest tests/ -v -m "not integration"

# 통합 테스트 (실제 API + 발송)
pytest tests/ -v -m integration

# 전체 테스트
pytest tests/ -v

# 커버리지
pytest tests/ -v --cov=app --cov-report=term-missing
```

**Windows에서는 반드시 `PYTHONIOENCODING=utf-8` 사용** (한글 CP949 인코딩 에러 방지)

## Architecture

```
[공공데이터포털 API] → HousingCollector → SQLite DB
                                            ↓
                                  ┌─────────┴─────────┐
                                  ↓                   ↓
                            ExcelBuilder        ReportGenerator (GPT-4o-mini)
                                  ↓                   ↓
                              .xlsx 파일         HTML + Text 리포트
                                  └─────────┬─────────┘
                                            ↓
                                    ChannelDispatch
                                   ┌────────┼────────┐
                                   ↓        ↓        ↓
                                Email    Slack    KakaoTalk
                               (SMTP)  (Webhook) (보류)
```

### 파이프라인 단계 (app/main.py)

1. **Collect** — 공공데이터포털 API → SQLite (UPSERT, 상태 자동 분류)
2. **Build** — 엑셀 3시트(신규/접수중/마감임박) + GPT 분석 리포트
3. **Dispatch** — 이메일(Gmail SMTP) + Slack(Webhook) 독립 발송
4. **Log** — send_logs 테이블에 발송 이력 기록

### 주요 설계 패턴

- **OpenAI 클라이언트 주입**: `ReportGenerator(openai_client=mock)` — 테스트 시 mock 사용
- **채널 독립 발송**: 1개 채널 실패해도 나머지 채널은 계속 발송
- **날짜 정규화**: API 응답 `YYYYMMDD`와 `YYYY-MM-DD` 혼재 → `normalize_date()` 통일
- **필드명 매핑**: 엔드포인트별 필드명 차이(`HOUSE_DTL_SECD` vs `HOUSE_DETAIL_SECD`) → `FIELD_MAP` 딕셔너리
- **이메일 inline style**: 웹메일(네이버, Gmail)이 `<style>` 태그 제거하므로 모든 CSS inline 적용

## Configuration

- **`.env`**: API 키, Gmail 비밀번호, Slack Webhook URL
- **`config/settings.yaml`**: 수집/리포트/엑셀 설정
- **`config/recipients.yaml`**: 이메일 수신자 목록
- **`prompts/report.txt`**: AI 리포트 프롬프트 (수도권 중심 분석)

## Key Gotchas

- 공공데이터포털 API 일 호출 한도 40,000건 (충분)
- `pytest.ini`에 `markers = integration` 설정 — `@pytest.mark.integration` 사용
- 이메일 첨부: `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` MIME + RFC 2231 한글 파일명
- 수도권 = 서울, 경기, 인천만 (대구/부산/광주 등은 비수도권)
- 에러 발생 시 Slack으로 에러 알림 자동 발송 (`_send_slack_error()`)
