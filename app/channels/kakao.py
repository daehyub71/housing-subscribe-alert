"""카카오톡 나에게 보내기 발송"""
import json
import logging

import requests

logger = logging.getLogger(__name__)

KAKAO_MEMO_URL = "https://kapi.kakao.com/v2/api/talk/memo/default/send"


class KakaoSender:
    """카카오톡 나에게 보내기 발송기"""

    def __init__(self, access_token: str):
        self.access_token = access_token

    def _build_template(self, report: dict) -> dict:
        from datetime import date as _date

        new = report.get("new_count", 0)
        closing = report.get("closing_count", 0)
        today = _date.today().strftime("%Y.%m.%d")

        closing_items = report.get("closing_items", [])
        highlight_items = report.get("highlight_items", [])

        # 본문 조립 (알림톡 스타일)
        lines = [
            f"🏠 오늘의 청약 알리미 ({today})",
            "",
            "바쁜 일상 속, 놓치기 쉬운 핵심 청약 정보를 정리해 드립니다.",
            "",
            "📊 [오늘의 현황]",
            f"• 신규 공고: {new}건",
            f"• 마감 임박: {closing}건",
        ]

        # 마감 임박
        if closing_items:
            lines.append("")
            lines.append("🚨 [긴급! 오늘 마감 단지]")
            for item in closing_items[:3]:
                name = item.get("name", "")
                region = item.get("region", "")
                units = item.get("units", "")
                lines.append(f"• {name} ({region})")
                lines.append(f" - {units}세대 대단지")
                lines.append(" - 오늘 접수 마감이니 서둘러 확인하세요!")

        # 신규 하이라이트
        if highlight_items:
            lines.append("")
            lines.append("✨ [주요 신규 단지]")
            for item in highlight_items[:3]:
                name = item.get("name", "")
                region = item.get("region", "")
                lines.append(f"• {name} ({region})")

        lines.append("")
        lines.append("상세한 분석 리포트와 전체 리스트는 아래 버튼을 통해 확인하실 수 있습니다.")

        content = "\n".join(lines)

        return {
            "object_type": "text",
            "text": content,
            "link": {
                "web_url": "https://www.applyhome.co.kr",
                "mobile_web_url": "https://www.applyhome.co.kr",
            },
            "button_title": "청약홈 바로가기",
        }

    def send(self, report: dict) -> dict:
        if not self.access_token:
            return {"channel": "kakao", "status": "skipped", "recipient_count": 0, "error_message": None}

        try:
            template = self._build_template(report)
            resp = requests.post(
                KAKAO_MEMO_URL,
                headers={"Authorization": f"Bearer {self.access_token}"},
                data={"template_object": json.dumps(template, ensure_ascii=False)},
                timeout=10,
            )

            if resp.status_code == 200:
                logger.info("카카오톡 발송 성공")
                return {"channel": "kakao", "status": "success", "recipient_count": 1, "error_message": None}
            else:
                logger.error(f"카카오톡 발송 실패: {resp.status_code} {resp.text}")
                return {"channel": "kakao", "status": "failure", "recipient_count": 0, "error_message": resp.text}

        except Exception as e:
            logger.error(f"카카오톡 발송 에러: {e}")
            return {"channel": "kakao", "status": "failure", "recipient_count": 0, "error_message": str(e)}
