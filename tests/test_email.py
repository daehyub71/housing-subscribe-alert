"""Gmail SMTP 발송 테스트 (TDD Red → Green)"""
import pytest
from datetime import date
from pathlib import Path
from unittest.mock import MagicMock, patch


@pytest.fixture
def sample_report():
    return {
        "html": "<h2>오늘의 청약 리포트</h2><p>테스트</p>",
        "text": "오늘의 청약 리포트\n테스트",
        "new_count": 3,
        "active_count": 5,
        "closing_count": 2,
    }


@pytest.fixture
def sample_excel(tmp_path):
    path = tmp_path / "청약정보_2026-03-20.xlsx"
    path.write_bytes(b"fake excel content")
    return path


class TestEmailSender:

    @patch("app.channels.email.smtplib.SMTP")
    def test_send_success(self, mock_smtp_cls, sample_report, sample_excel):
        """이메일 발송 성공 시 SendResult 반환"""
        from app.channels.email import EmailSender

        mock_smtp = MagicMock()
        mock_smtp_cls.return_value.__enter__ = MagicMock(return_value=mock_smtp)
        mock_smtp_cls.return_value.__exit__ = MagicMock(return_value=False)

        sender = EmailSender(
            gmail_address="test@gmail.com",
            gmail_app_password="password",
            recipients=[{"name": "홍길동", "address": "hong@test.com"}],
        )
        result = sender.send(
            report=sample_report,
            excel_path=sample_excel,
        )

        assert result["status"] == "success"
        assert result["channel"] == "email"
        assert result["recipient_count"] == 1

    @patch("app.channels.email.smtplib.SMTP")
    def test_send_with_multiple_recipients(self, mock_smtp_cls, sample_report, sample_excel):
        """여러 수신자에게 발송"""
        from app.channels.email import EmailSender

        mock_smtp = MagicMock()
        mock_smtp_cls.return_value.__enter__ = MagicMock(return_value=mock_smtp)
        mock_smtp_cls.return_value.__exit__ = MagicMock(return_value=False)

        sender = EmailSender(
            gmail_address="test@gmail.com",
            gmail_app_password="password",
            recipients=[
                {"name": "A", "address": "a@test.com"},
                {"name": "B", "address": "b@test.com"},
            ],
        )
        result = sender.send(report=sample_report, excel_path=sample_excel)
        assert result["recipient_count"] == 2

    def test_subject_pattern(self, sample_report):
        """메일 제목 패턴 검증"""
        from app.channels.email import EmailSender

        sender = EmailSender("t@t.com", "pw", [])
        subject = sender._build_subject(sample_report)
        assert "[청약알리미]" in subject
        assert date.today().isoformat() in subject
        assert "신규 3건" in subject

    @patch("app.channels.email.smtplib.SMTP")
    def test_send_failure_returns_error(self, mock_smtp_cls, sample_report, sample_excel):
        """발송 실패 시 failure 반환"""
        from app.channels.email import EmailSender

        mock_smtp_cls.side_effect = Exception("SMTP Error")

        sender = EmailSender("t@t.com", "pw", [{"name": "A", "address": "a@t.com"}])
        result = sender.send(report=sample_report, excel_path=sample_excel)

        assert result["status"] == "failure"
        assert result["error_message"] is not None

    def test_html_body_contains_report(self, sample_report, sample_excel):
        """HTML 본문에 리포트 내용 포함"""
        from app.channels.email import EmailSender

        sender = EmailSender("t@t.com", "pw", [{"name": "A", "address": "a@t.com"}])
        msg = sender._build_message(sample_report, sample_excel)

        # multipart 메시지에서 HTML 파트 찾기
        html_part = None
        for part in msg.walk():
            if part.get_content_type() == "text/html":
                html_part = part.get_payload(decode=True).decode("utf-8")
                break
        assert html_part is not None
        assert "오늘의 청약 리포트" in html_part
