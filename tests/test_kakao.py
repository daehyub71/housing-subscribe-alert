"""카카오톡 나에게 보내기 테스트 (TDD Red → Green)"""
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


class TestKakaoSender:

    @patch("app.channels.kakao.requests.post")
    def test_send_success(self, mock_post, sample_report):
        """카카오 발송 성공"""
        from app.channels.kakao import KakaoSender

        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {"result_code": 0}

        sender = KakaoSender(access_token="test-token")
        result = sender.send(report=sample_report)

        assert result["status"] == "success"
        assert result["channel"] == "kakao"

    @patch("app.channels.kakao.requests.post")
    def test_send_failure(self, mock_post, sample_report):
        """카카오 발송 실패"""
        from app.channels.kakao import KakaoSender

        mock_post.return_value.status_code = 401
        mock_post.return_value.text = "Unauthorized"

        sender = KakaoSender(access_token="expired-token")
        result = sender.send(report=sample_report)

        assert result["status"] == "failure"
        assert result["error_message"] is not None

    def test_skip_when_no_token(self, sample_report):
        """토큰 없으면 skip"""
        from app.channels.kakao import KakaoSender

        sender = KakaoSender(access_token="")
        result = sender.send(report=sample_report)

        assert result["status"] == "skipped"

    @patch("app.channels.kakao.requests.post")
    def test_message_text_content(self, mock_post, sample_report):
        """메시지에 텍스트 요약 포함"""
        from app.channels.kakao import KakaoSender

        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {"result_code": 0}

        sender = KakaoSender(access_token="test-token")
        sender.send(report=sample_report)

        call_data = mock_post.call_args.kwargs.get("data") or mock_post.call_args[1].get("data")
        assert "청약" in str(call_data) or "신규" in str(call_data)

    @patch("app.channels.kakao.requests.post")
    def test_exception_returns_failure(self, mock_post, sample_report):
        """네트워크 에러 시 failure"""
        from app.channels.kakao import KakaoSender

        mock_post.side_effect = Exception("Network Error")

        sender = KakaoSender(access_token="test-token")
        result = sender.send(report=sample_report)

        assert result["status"] == "failure"
