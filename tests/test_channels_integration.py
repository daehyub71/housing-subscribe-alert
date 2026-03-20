"""채널 통합 테스트 — 실제 발송

실행: pytest tests/test_channels_integration.py -v -m integration
"""
import pytest
from datetime import date
from pathlib import Path

from app.utils.config import load_env_config, load_recipients
from app.db.database import get_engine, get_session
from app.db.models import HousingAnnouncement
from app.services.excel import ExcelBuilder


def _build_real_report(session) -> dict:
    """실제 DB 데이터 기반 리포트 조립"""
    new_items = session.query(HousingAnnouncement).filter_by(status="신규").limit(5).all()
    closing_items = session.query(HousingAnnouncement).filter_by(status="마감임박").limit(3).all()
    new_count = session.query(HousingAnnouncement).filter_by(status="신규").count()
    active_count = session.query(HousingAnnouncement).filter_by(status="접수중").count()
    closing_count = session.query(HousingAnnouncement).filter_by(status="마감임박").count()

    highlight_data = [
        {
            "name": a.house_nm,
            "region": a.subscrpt_area_nm or "",
            "units": a.tot_suply_hshldco or 0,
            "extra": "분양가상한제 적용" if a.parcprc_uls_at == "Y" else "",
        }
        for a in new_items
    ]
    closing_data = [
        {
            "name": a.house_nm,
            "region": a.subscrpt_area_nm or "",
            "units": a.tot_suply_hshldco or 0,
            "end_date": a.rcept_endde or "",
        }
        for a in closing_items
    ]

    return {
        "html": (
            "<h2>오늘의 청약 리포트 (통합 테스트)</h2>"
            f"<p>신규 {new_count}건, 접수중 {active_count}건, 마감임박 {closing_count}건</p>"
            "<h3>신규 공고</h3>"
            + "".join(
                f"<p><strong>{a.house_nm}</strong> ({a.subscrpt_area_nm}) - {a.tot_suply_hshldco}세대</p>"
                for a in new_items
            )
        ),
        "text": f"오늘의 청약 요약: 신규 {new_count}건, 마감임박 {closing_count}건",
        "new_count": new_count,
        "active_count": active_count,
        "closing_count": closing_count,
        "highlight_items": highlight_data,
        "closing_items": closing_data,
    }


@pytest.mark.integration
class TestEmailIntegration:
    """실제 Gmail 발송 테스트"""

    def test_send_real_email(self, tmp_path):
        """실제 이메일 발송"""
        from app.channels.email import EmailSender

        config = load_env_config()
        recipients = load_recipients()

        if not config.gmail_address or not config.gmail_app_password:
            pytest.skip("Gmail credentials not configured")

        engine = get_engine()
        session = get_session(engine)
        report = _build_real_report(session)

        # 엑셀 생성
        excel_builder = ExcelBuilder(session=session)
        excel_path = excel_builder.build(output_dir=tmp_path)

        sender = EmailSender(
            gmail_address=config.gmail_address,
            gmail_app_password=config.gmail_app_password,
            recipients=recipients.get("email", []),
        )
        result = sender.send(report=report, excel_path=excel_path)

        print(f"\n이메일 발송 결과: {result}")
        assert result["status"] == "success"
        assert result["recipient_count"] >= 1
        session.close()


@pytest.mark.integration
class TestSlackIntegration:
    """실제 Slack 발송 테스트"""

    def test_send_real_slack(self):
        """실제 Slack 발송"""
        from app.channels.slack import SlackSender

        config = load_env_config()

        if not config.slack_webhook_url:
            pytest.skip("Slack webhook URL not configured")

        engine = get_engine()
        session = get_session(engine)
        report = _build_real_report(session)

        sender = SlackSender(webhook_url=config.slack_webhook_url)
        result = sender.send(report=report)

        print(f"\nSlack 발송 결과: {result}")
        assert result["status"] == "success"
        session.close()


@pytest.mark.integration
class TestKakaoIntegration:
    """실제 카카오톡 발송 테스트"""

    def test_send_real_kakao(self):
        """실제 카카오톡 나에게 보내기"""
        from app.channels.kakao import KakaoSender

        config = load_env_config()

        if not config.kakao_access_token:
            pytest.skip("Kakao access token not configured")

        engine = get_engine()
        session = get_session(engine)
        report = _build_real_report(session)

        sender = KakaoSender(access_token=config.kakao_access_token)
        result = sender.send(report=report)

        print(f"\n카카오톡 발송 결과: {result}")
        assert result["status"] == "success"
        session.close()
