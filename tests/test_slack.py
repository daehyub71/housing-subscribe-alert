"""Slack Webhook 발송 테스트 (TDD Red → Green)"""
import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture
def sample_report():
    return {
        "html": "<h2>리포트</h2>",
        "text": "오늘의 청약 요약\n신규 3건, 마감임박 1건",
        "new_count": 3,
        "active_count": 5,
        "closing_count": 1,
    }


class TestSlackSender:

    @patch("app.channels.slack.requests.post")
    def test_send_success(self, mock_post, sample_report):
        """Slack 발송 성공"""
        from app.channels.slack import SlackSender

        mock_post.return_value.status_code = 200

        sender = SlackSender(webhook_url="https://hooks.slack.com/test")
        result = sender.send(report=sample_report)

        assert result["status"] == "success"
        assert result["channel"] == "slack"
        mock_post.assert_called_once()

    @patch("app.channels.slack.requests.post")
    def test_send_failure(self, mock_post, sample_report):
        """Slack 발송 실패"""
        from app.channels.slack import SlackSender

        mock_post.return_value.status_code = 500
        mock_post.return_value.text = "Server Error"

        sender = SlackSender(webhook_url="https://hooks.slack.com/test")
        result = sender.send(report=sample_report)

        assert result["status"] == "failure"

    def test_skip_when_no_url(self, sample_report):
        """Webhook URL 없으면 skip"""
        from app.channels.slack import SlackSender

        sender = SlackSender(webhook_url="")
        result = sender.send(report=sample_report)

        assert result["status"] == "skipped"

    @patch("app.channels.slack.requests.post")
    def test_message_contains_summary(self, mock_post, sample_report):
        """메시지에 요약 정보 포함"""
        from app.channels.slack import SlackSender

        mock_post.return_value.status_code = 200

        sender = SlackSender(webhook_url="https://hooks.slack.com/test")
        sender.send(report=sample_report)

        call_json = mock_post.call_args.kwargs.get("json") or mock_post.call_args[1].get("json")
        payload_str = str(call_json)
        assert "신규" in payload_str or "3" in payload_str
