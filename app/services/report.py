"""AI 분석 리포트 생성기"""
import logging
import re
from datetime import date
from pathlib import Path
from typing import Optional

from openai import OpenAI

from app.db.models import HousingAnnouncement

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).parent.parent.parent
PROMPTS_DIR = PROJECT_ROOT / "prompts"


def _load_prompt() -> str:
    """프롬프트 템플릿 로딩"""
    path = PROMPTS_DIR / "report.txt"
    return path.read_text(encoding="utf-8")


def _format_announcement_list(items: list[HousingAnnouncement]) -> str:
    """공고 리스트를 텍스트로 포맷팅"""
    if not items:
        return "(없음)"
    lines = []
    for ann in items:
        parts = [
            f"- **{ann.house_nm}**",
            f"({ann.subscrpt_area_nm})",
            f"{ann.tot_suply_hshldco or '?'}세대",
        ]
        if ann.rcept_bgnde and ann.rcept_endde:
            parts.append(f"접수: {ann.rcept_bgnde} ~ {ann.rcept_endde}")
        if ann.cnstrct_entrps_nm:
            parts.append(f"시공: {ann.cnstrct_entrps_nm}")
        if ann.parcprc_uls_at == "Y":
            parts.append("[분양가상한제]")
        lines.append(" / ".join(parts))
    return "\n".join(lines)


def _strip_html(html: str) -> str:
    """HTML 태그 제거 → 텍스트 변환"""
    text = re.sub(r"<br\s*/?>", "\n", html)
    text = re.sub(r"</(p|h[1-6]|li|div)>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


class ReportGenerator:
    """AI 분석 리포트 생성기"""

    def __init__(
        self,
        session,
        openai_client: Optional[OpenAI] = None,
        model: str = "gpt-4o-mini",
        max_tokens: int = 8000,
        temperature: float = 0.7,
    ):
        self.session = session
        self.client = openai_client
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature

    def _query_by_status(self, status: str) -> list[HousingAnnouncement]:
        return (
            self.session.query(HousingAnnouncement)
            .filter_by(status=status)
            .order_by(HousingAnnouncement.rcept_endde)
            .all()
        )

    def _build_prompt(self) -> str:
        """프롬프트 조립"""
        new_items = self._query_by_status("신규")
        active_items = self._query_by_status("접수중")
        closing_items = self._query_by_status("마감임박")

        template = _load_prompt()
        return template.format(
            date=date.today().strftime("%Y년 %m월 %d일"),
            new_count=len(new_items),
            new_list=_format_announcement_list(new_items),
            active_count=len(active_items),
            active_list=_format_announcement_list(active_items),
            closing_count=len(closing_items),
            closing_list=_format_announcement_list(closing_items),
        )

    def generate(self) -> dict:
        """리포트 생성"""
        new_count = self.session.query(HousingAnnouncement).filter_by(status="신규").count()
        active_count = self.session.query(HousingAnnouncement).filter_by(status="접수중").count()
        closing_count = self.session.query(HousingAnnouncement).filter_by(status="마감임박").count()

        prompt = self._build_prompt()

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )
            html = response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"리포트 생성 실패: {e}")
            html = (
                f"<h2>오늘의 청약 리포트 ({date.today().isoformat()})</h2>"
                f"<p>리포트 자동 생성 중 오류가 발생했습니다.</p>"
                f"<p>신규 {new_count}건, 접수중 {active_count}건, 마감임박 {closing_count}건</p>"
            )

        text = _strip_html(html)

        return {
            "html": html,
            "text": text,
            "new_count": new_count,
            "active_count": active_count,
            "closing_count": closing_count,
        }
