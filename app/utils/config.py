"""설정 로더 — .env + YAML 파일"""
import os
from dataclasses import dataclass
from pathlib import Path

import yaml
from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).parent.parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"


@dataclass
class EnvConfig:
    """환경 변수 설정"""
    data_go_kr_service_key: str
    openai_api_key: str
    gmail_address: str = ""
    gmail_app_password: str = ""
    slack_webhook_url: str = ""
    kakao_rest_api_key: str = ""
    kakao_access_token: str = ""
    kakao_refresh_token: str = ""


def load_env_config() -> EnvConfig:
    """환경 변수를 로딩하여 EnvConfig 반환. 필수 키 누락 시 ValueError."""
    service_key = os.getenv("DATA_GO_KR_SERVICE_KEY", "")
    openai_key = os.getenv("OPENAI_API_KEY", "")

    if not service_key or not openai_key:
        raise ValueError(
            "필수 환경 변수가 설정되지 않았습니다: "
            "DATA_GO_KR_SERVICE_KEY, OPENAI_API_KEY"
        )

    return EnvConfig(
        data_go_kr_service_key=service_key,
        openai_api_key=openai_key,
        gmail_address=os.getenv("GMAIL_ADDRESS", ""),
        gmail_app_password=os.getenv("GMAIL_APP_PASSWORD", ""),
        slack_webhook_url=os.getenv("SLACK_WEBHOOK_URL", ""),
        kakao_rest_api_key=os.getenv("KAKAO_REST_API_KEY", ""),
        kakao_access_token=os.getenv("KAKAO_ACCESS_TOKEN", ""),
        kakao_refresh_token=os.getenv("KAKAO_REFRESH_TOKEN", ""),
    )


def load_settings() -> dict:
    """config/settings.yaml 로딩"""
    path = CONFIG_DIR / "settings.yaml"
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_recipients() -> dict:
    """config/recipients.yaml 로딩"""
    path = CONFIG_DIR / "recipients.yaml"
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)
