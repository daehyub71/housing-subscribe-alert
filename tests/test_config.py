"""설정 모듈 테스트 (TDD Red → Green)"""
import os
import pytest
from pathlib import Path


class TestLoadEnv:
    """환경 변수 로딩 테스트"""

    def test_load_api_keys_from_env(self, tmp_path, monkeypatch):
        """필수 환경 변수가 로딩되어야 한다"""
        monkeypatch.setenv("DATA_GO_KR_SERVICE_KEY", "test-key-123")
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test-456")

        from app.utils.config import load_env_config

        config = load_env_config()
        assert config.data_go_kr_service_key == "test-key-123"
        assert config.openai_api_key == "sk-test-456"

    def test_missing_required_key_raises_error(self, monkeypatch):
        """필수 키 누락 시 에러가 발생해야 한다"""
        monkeypatch.delenv("DATA_GO_KR_SERVICE_KEY", raising=False)
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)

        from app.utils.config import load_env_config

        with pytest.raises(ValueError):
            load_env_config()

    def test_optional_keys_default_to_empty(self, monkeypatch):
        """선택 키는 빈 문자열 기본값이어야 한다"""
        monkeypatch.setenv("DATA_GO_KR_SERVICE_KEY", "test-key")
        monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
        monkeypatch.delenv("SLACK_WEBHOOK_URL", raising=False)
        monkeypatch.delenv("KAKAO_ACCESS_TOKEN", raising=False)

        from app.utils.config import load_env_config

        config = load_env_config()
        assert config.slack_webhook_url == ""
        assert config.kakao_access_token == ""


class TestLoadSettings:
    """settings.yaml 로딩 테스트"""

    def test_load_settings_yaml(self):
        """settings.yaml이 정상 로딩되어야 한다"""
        from app.utils.config import load_settings

        settings = load_settings()
        assert settings["collection"]["api_timeout_sec"] == 30
        assert settings["collection"]["retry_count"] == 3
        assert settings["collection"]["closing_soon_days"] == 3
        assert settings["schedule"]["hour"] == 8
        assert settings["schedule"]["minute"] == 30
        assert settings["report"]["max_chars"] == 6000

    def test_load_settings_collection_defaults(self):
        """수집 설정 기본값 확인"""
        from app.utils.config import load_settings

        settings = load_settings()
        assert settings["collection"]["per_page"] == 100
        assert "api_base_url" in settings["collection"]


class TestLoadRecipients:
    """recipients.yaml 로딩 테스트"""

    def test_load_recipients(self):
        """수신자 목록이 로딩되어야 한다"""
        from app.utils.config import load_recipients

        recipients = load_recipients()
        assert "email" in recipients
        assert isinstance(recipients["email"], list)
        assert len(recipients["email"]) > 0
        assert "address" in recipients["email"][0]

    def test_recipients_has_slack_config(self):
        """Slack 설정이 포함되어야 한다"""
        from app.utils.config import load_recipients

        recipients = load_recipients()
        assert "slack" in recipients
        assert "channel" in recipients["slack"]

    def test_recipients_has_kakao_config(self):
        """카카오 설정이 포함되어야 한다"""
        from app.utils.config import load_recipients

        recipients = load_recipients()
        assert "kakao" in recipients
        assert "enabled" in recipients["kakao"]
