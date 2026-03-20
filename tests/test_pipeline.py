"""파이프라인 통합 테스트 (TDD Red → Green)"""
import pytest
from datetime import date
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.db.models import HousingAnnouncement


@pytest.fixture
def db_with_data(tmp_db):
    """파이프라인 테스트용 DB"""
    items = [
        HousingAnnouncement(
            house_manage_no="2026000001", pblanc_no="2026000001",
            house_nm="테스트아파트", house_secd_nm="APT",
            subscrpt_area_nm="서울", tot_suply_hshldco=300,
            rcept_bgnde="2026-04-01", rcept_endde="2026-04-05",
            cnstrct_entrps_nm="테스트건설", status="신규",
        ),
        HousingAnnouncement(
            house_manage_no="2026000002", pblanc_no="2026000002",
            house_nm="마감임박아파트", house_secd_nm="APT",
            subscrpt_area_nm="경기", tot_suply_hshldco=200,
            rcept_bgnde="2026-03-10", rcept_endde="2026-03-22",
            status="마감임박",
        ),
    ]
    for item in items:
        tmp_db.add(item)
    tmp_db.commit()
    return tmp_db


class TestPipeline:

    @patch("app.main.HousingCollector")
    @patch("app.main.ReportGenerator")
    @patch("app.main.EmailSender")
    @patch("app.main.SlackSender")
    @patch("app.main.KakaoSender")
    def test_run_once_full_pipeline(
        self, mock_kakao, mock_slack, mock_email, mock_report, mock_collector
    ):
        """--run-once 전체 파이프라인 mock 동작"""
        from app.main import run_once

        # mock 설정
        mock_collector.return_value.collect.return_value = {"total_collected": 10, "errors": []}
        mock_report.return_value.generate.return_value = {
            "html": "<h2>test</h2>", "text": "test",
            "new_count": 3, "active_count": 5, "closing_count": 1,
        }
        mock_email.return_value.send.return_value = {"channel": "email", "status": "success", "recipient_count": 2, "error_message": None}
        mock_slack.return_value.send.return_value = {"channel": "slack", "status": "success", "recipient_count": 1, "error_message": None}
        mock_kakao.return_value.send.return_value = {"channel": "kakao", "status": "success", "recipient_count": 1, "error_message": None}

        result = run_once()

        assert result["collected"] == 10
        assert result["send_results"] is not None
        assert len(result["send_results"]) == 3

    @patch("app.main.HousingCollector")
    def test_collect_zero_skips_report(self, mock_collector):
        """수집 0건 시 리포트/발송 스킵"""
        from app.main import run_once

        mock_collector.return_value.collect.return_value = {"total_collected": 0, "errors": []}

        result = run_once()

        assert result["collected"] == 0
        assert result.get("skipped") is True

    @patch("app.main.HousingCollector")
    @patch("app.main.ReportGenerator")
    @patch("app.main.EmailSender")
    @patch("app.main.SlackSender")
    @patch("app.main.KakaoSender")
    def test_one_channel_failure_continues(
        self, mock_kakao, mock_slack, mock_email, mock_report, mock_collector
    ):
        """1개 채널 실패해도 나머지 발송 계속"""
        from app.main import run_once

        mock_collector.return_value.collect.return_value = {"total_collected": 5, "errors": []}
        mock_report.return_value.generate.return_value = {
            "html": "<h2>test</h2>", "text": "test",
            "new_count": 1, "active_count": 2, "closing_count": 0,
        }
        mock_email.return_value.send.side_effect = Exception("SMTP down")
        mock_slack.return_value.send.return_value = {"channel": "slack", "status": "success", "recipient_count": 1, "error_message": None}
        mock_kakao.return_value.send.return_value = {"channel": "kakao", "status": "success", "recipient_count": 1, "error_message": None}

        result = run_once()

        # 전체 결과에 에러가 있지만 다른 채널은 동작
        send_results = result["send_results"]
        statuses = [r["status"] for r in send_results if isinstance(r, dict)]
        assert "success" in statuses
