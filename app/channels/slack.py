"""Slack Incoming Webhook 발송"""
import json
import logging

import requests

logger = logging.getLogger(__name__)


class SlackSender:
    """Slack Webhook 발송기"""

    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url

    def _build_blocks(self, report: dict) -> list:
        from datetime import date as _date

        new = report.get("new_count", 0)
        active = report.get("active_count", 0)
        closing = report.get("closing_count", 0)
        today = _date.today().strftime("%Y.%m.%d")

        closing_items = report.get("closing_items", [])
        highlight_items = report.get("highlight_items", [])

        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"🏠 오늘의 청약 알리미 ({today})",
                    "emoji": True,
                }
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*신규 공고:* {new}건"},
                    {"type": "mrkdwn", "text": f"*마감 임박:* {closing}건"},
                ]
            },
            {"type": "divider"},
        ]

        # 마감 임박 긴급 안내
        if closing_items:
            closing_lines = []
            for item in closing_items[:3]:
                name = item.get("name", "")
                region = item.get("region", "")
                units = item.get("units", "")
                end_date = item.get("end_date", "")
                closing_lines.append(
                    f"*{name}* / ({region}) / {units}세대\n"
                    f"접수 마감일이 오늘(*{end_date}*)입니다! 서둘러 확인하세요."
                )
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": "*[🚨 마감 임박 긴급 안내]*\n" + "\n".join(closing_lines),
                }
            })
        else:
            blocks.append({
                "type": "section",
                "text": {"type": "mrkdwn", "text": "*[🚨 마감 임박 긴급 안내]*\n현재 마감 임박 단지가 없습니다."}
            })

        # 신규 하이라이트
        if highlight_items:
            hl_lines = []
            for item in highlight_items[:5]:
                name = item.get("name", "")
                region = item.get("region", "")
                units = item.get("units", "")
                extra = item.get("extra", "")
                hl_lines.append(f"• *{name}* ({region}) | {units}세대{' | ' + extra if extra else ''}")
            blocks.append({
                "type": "section",
                "text": {"type": "mrkdwn", "text": "*[✨ 주요 신규 공고 하이라이트]*"}
            })
            blocks.append({
                "type": "section",
                "text": {"type": "mrkdwn", "text": "\n".join(hl_lines)}
            })
        else:
            # fallback: 텍스트 요약 사용
            text = report.get("text", "")
            summary = text[:2000] if len(text) > 2000 else text
            blocks.append({
                "type": "section",
                "text": {"type": "mrkdwn", "text": summary}
            })

        # 액션 버튼
        blocks.append({
            "type": "actions",
            "elements": [
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "전체 리포트 보기", "emoji": True},
                    "value": "view_full_report",
                    "url": "https://www.applyhome.co.kr",
                    "action_id": "actionId-0",
                },
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "청약홈 바로가기", "emoji": True},
                    "value": "go_to_applyhome",
                    "url": "https://www.applyhome.co.kr",
                    "action_id": "actionId-1",
                },
            ]
        })

        # 면책 고지
        blocks.append({
            "type": "context",
            "elements": [{
                "type": "mrkdwn",
                "text": "본 내용은 정보 제공 목적이며, 상세 내용은 청약홈 공고문을 반드시 확인하시기 바랍니다."
            }]
        })

        return blocks

    def send(self, report: dict) -> dict:
        if not self.webhook_url:
            return {"channel": "slack", "status": "skipped", "recipient_count": 0, "error_message": None}

        try:
            blocks = self._build_blocks(report)
            resp = requests.post(
                self.webhook_url,
                json={"blocks": blocks},
                timeout=10,
            )

            if resp.status_code == 200:
                logger.info("Slack 발송 성공")
                return {"channel": "slack", "status": "success", "recipient_count": 1, "error_message": None}
            else:
                logger.error(f"Slack 발송 실패: {resp.status_code} {resp.text}")
                return {"channel": "slack", "status": "failure", "recipient_count": 0, "error_message": resp.text}

        except Exception as e:
            logger.error(f"Slack 발송 에러: {e}")
            return {"channel": "slack", "status": "failure", "recipient_count": 0, "error_message": str(e)}
