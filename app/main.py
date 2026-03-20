"""CLI 엔트리포인트 — 파이프라인 오케스트레이션"""
import argparse
import logging
import traceback
from datetime import date
from pathlib import Path

from app.collectors.housing import HousingCollector
from app.services.excel import ExcelBuilder
from app.services.report import ReportGenerator
from app.channels.email import EmailSender
from app.channels.slack import SlackSender
from app.channels.kakao import KakaoSender
from app.db.database import create_tables, get_session
from app.db.models import SendLog
from app.utils.config import load_env_config, load_settings, load_recipients

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).parent.parent


def _setup_logging():
    """통일된 로깅 설정"""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def _send_slack_error(config, message: str):
    """Slack으로 에러 알림 발송 (파이프라인 실패 시)"""
    try:
        if not config.slack_webhook_url:
            return
        import requests
        requests.post(
            config.slack_webhook_url,
            json={"blocks": [
                {"type": "header", "text": {"type": "plain_text", "text": "🚨 청약알리미 파이프라인 에러", "emoji": True}},
                {"type": "section", "text": {"type": "mrkdwn", "text": f"```{message[:2500]}```"}},
                {"type": "context", "elements": [{"type": "mrkdwn", "text": f"발생 시각: {date.today().isoformat()}"}]},
            ]},
            timeout=10,
        )
    except Exception:
        pass  # 에러 알림 실패는 무시


def run_once() -> dict:
    """1회 파이프라인 실행: 수집 → 엑셀 → 리포트 → 발송"""
    _setup_logging()

    logger.info("=" * 60)
    logger.info("housing-subscribe-alert 파이프라인 시작")
    logger.info("=" * 60)

    config = load_env_config()
    settings = load_settings()
    recipients = load_recipients()

    engine = create_tables()
    session = get_session(engine)

    # 1. Collect
    logger.info("[1/4] 데이터 수집")
    try:
        collector = HousingCollector(
            service_key=config.data_go_kr_service_key,
            per_page=settings["collection"].get("per_page", 100),
            timeout=settings["collection"].get("api_timeout_sec", 30),
            retry_count=settings["collection"].get("retry_count", 3),
            closing_soon_days=settings["collection"].get("closing_soon_days", 3),
        )
        collect_result = collector.collect(session=session)
        collected = collect_result["total_collected"]
        collect_errors = collect_result.get("errors", [])

        if collect_errors:
            logger.warning(f"수집 중 에러 {len(collect_errors)}건: {collect_errors}")

        logger.info(f"수집 완료: {collected}건")
    except Exception as e:
        error_msg = f"수집 단계 실패: {e}\n{traceback.format_exc()}"
        logger.error(error_msg)
        _send_slack_error(config, error_msg)
        session.close()
        return {"collected": 0, "skipped": True, "error": str(e)}

    if collected == 0:
        logger.info("수집 데이터 없음 — 리포트/발송 스킵")
        session.close()
        return {"collected": 0, "skipped": True}

    # 2. Build (엑셀 + 리포트)
    logger.info("[2/4] 엑셀 + AI 리포트 생성")
    excel_path = None
    report = None

    try:
        output_dir = PROJECT_ROOT / "output" / date.today().isoformat()
        excel_builder = ExcelBuilder(session=session)
        excel_path = excel_builder.build(output_dir=output_dir)
        logger.info(f"엑셀 저장: {excel_path}")
    except Exception as e:
        logger.error(f"엑셀 생성 실패: {e}", exc_info=True)
        _send_slack_error(config, f"엑셀 생성 실패: {e}")

    try:
        from openai import OpenAI
        openai_client = OpenAI(api_key=config.openai_api_key)
        report_gen = ReportGenerator(
            session=session,
            openai_client=openai_client,
            model=settings["report"].get("model", "gpt-4o-mini"),
            temperature=settings["report"].get("temperature", 0.7),
        )
        report = report_gen.generate()
        logger.info(f"리포트 생성 완료 (HTML {len(report['html'])}자)")
    except Exception as e:
        logger.error(f"리포트 생성 실패: {e}", exc_info=True)
        _send_slack_error(config, f"리포트 생성 실패: {e}")
        # fallback 리포트
        report = {
            "html": f"<h2>리포트 생성 오류</h2><p>{e}</p>",
            "text": f"리포트 생성 오류: {e}",
            "new_count": 0, "active_count": 0, "closing_count": 0,
        }

    # 3. Dispatch (멀티채널 발송)
    logger.info("[3/4] 멀티채널 발송")
    send_results = []

    # Email
    try:
        email_sender = EmailSender(
            gmail_address=config.gmail_address,
            gmail_app_password=config.gmail_app_password,
            recipients=recipients.get("email", []),
        )
        r = email_sender.send(report=report, excel_path=excel_path)
        send_results.append(r)
        logger.info(f"이메일: {r['status']} ({r.get('recipient_count', 0)}명)")
    except Exception as e:
        send_results.append({"channel": "email", "status": "failure", "recipient_count": 0, "error_message": str(e)})
        logger.error(f"이메일 에러: {e}", exc_info=True)

    # Slack
    try:
        slack_sender = SlackSender(webhook_url=config.slack_webhook_url)
        r = slack_sender.send(report=report)
        send_results.append(r)
        logger.info(f"Slack: {r['status']}")
    except Exception as e:
        send_results.append({"channel": "slack", "status": "failure", "recipient_count": 0, "error_message": str(e)})
        logger.error(f"Slack 에러: {e}", exc_info=True)

    # Kakao
    try:
        kakao_sender = KakaoSender(access_token=config.kakao_access_token)
        r = kakao_sender.send(report=report)
        send_results.append(r)
        logger.info(f"카카오: {r['status']}")
    except Exception as e:
        send_results.append({"channel": "kakao", "status": "failure", "recipient_count": 0, "error_message": str(e)})
        logger.error(f"카카오 에러: {e}", exc_info=True)

    # 4. Log (발송 이력)
    logger.info("[4/4] 발송 이력 저장")
    for r in send_results:
        if isinstance(r, dict):
            log = SendLog(
                send_date=date.today(),
                channel=r.get("channel", "unknown"),
                status=r.get("status", "unknown"),
                recipient_count=r.get("recipient_count", 0),
                new_count=report.get("new_count", 0),
                closing_count=report.get("closing_count", 0),
                error_message=r.get("error_message"),
            )
            session.add(log)
    session.commit()

    # 결과 요약
    success_count = sum(1 for r in send_results if isinstance(r, dict) and r.get("status") == "success")
    failure_count = sum(1 for r in send_results if isinstance(r, dict) and r.get("status") == "failure")
    skip_count = sum(1 for r in send_results if isinstance(r, dict) and r.get("status") == "skipped")

    logger.info("=" * 60)
    logger.info(f"파이프라인 완료 — 수집: {collected}건 | 발송: 성공 {success_count}, 실패 {failure_count}, 스킵 {skip_count}")
    logger.info("=" * 60)

    session.close()

    return {
        "collected": collected,
        "excel_path": str(excel_path) if excel_path else None,
        "report_length": len(report["html"]),
        "send_results": send_results,
    }


def main():
    parser = argparse.ArgumentParser(description="Housing Subscribe Alert")
    parser.add_argument("--run-once", action="store_true", default=True, help="1회 실행")
    parser.add_argument("--collect-only", action="store_true", help="수집만 실행")
    parser.add_argument("--report-only", action="store_true", help="리포트만 생성")
    args = parser.parse_args()

    run_once()


if __name__ == "__main__":
    main()
