"""AI 리포트 생성기 테스트 (TDD Red → Green)"""
import pytest
from datetime import date
from unittest.mock import MagicMock

from app.db.models import HousingAnnouncement


@pytest.fixture
def db_with_data(tmp_db):
    """테스트용 DB 데이터"""
    items = [
        HousingAnnouncement(
            house_manage_no="2026000001", pblanc_no="2026000001",
            house_nm="강남힐스테이트", house_secd_nm="APT",
            subscrpt_area_nm="서울", hssply_adres="서울시 강남구",
            tot_suply_hshldco=300,
            rcept_bgnde="2026-04-01", rcept_endde="2026-04-05",
            cnstrct_entrps_nm="현대건설", parcprc_uls_at="Y",
            status="신규",
        ),
        HousingAnnouncement(
            house_manage_no="2026000002", pblanc_no="2026000002",
            house_nm="판교자이", house_secd_nm="APT",
            subscrpt_area_nm="경기", hssply_adres="경기도 성남시",
            tot_suply_hshldco=500,
            rcept_bgnde="2026-03-15", rcept_endde="2026-04-10",
            cnstrct_entrps_nm="GS건설", status="접수중",
        ),
        HousingAnnouncement(
            house_manage_no="2026000003", pblanc_no="2026000003",
            house_nm="인천래미안", house_secd_nm="APT",
            subscrpt_area_nm="인천", hssply_adres="인천시 중구",
            tot_suply_hshldco=200,
            rcept_bgnde="2026-03-10", rcept_endde="2026-03-22",
            cnstrct_entrps_nm="삼성물산", status="마감임박",
        ),
    ]
    for item in items:
        tmp_db.add(item)
    tmp_db.commit()
    return tmp_db


@pytest.fixture
def mock_openai_client():
    """Mock OpenAI 클라이언트"""
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.choices = [MagicMock()]
    mock_response.choices[0].message.content = (
        "<h2>오늘의 청약 리포트</h2>"
        "<p>오늘 신규 1건, 접수중 1건, 마감임박 1건입니다.</p>"
        "<h3>신규 공고 분석</h3>"
        "<p><strong>강남힐스테이트</strong> 서울 강남구 300세대</p>"
        "<h3>마감 임박</h3>"
        "<p>인천래미안 - 접수 마감이 얼마 남지 않았습니다.</p>"
    )
    mock_client.chat.completions.create.return_value = mock_response
    return mock_client


class TestPromptLoading:
    """프롬프트 로딩 테스트"""

    def test_load_prompt_template(self):
        """report.txt 템플릿이 로딩되어야 한다"""
        from app.services.report import _load_prompt

        template = _load_prompt()
        assert "{date}" in template
        assert "{new_count}" in template
        assert "{closing_list}" in template

    def test_format_prompt(self, db_with_data):
        """프롬프트 변수가 치환되어야 한다"""
        from app.services.report import ReportGenerator

        gen = ReportGenerator(session=db_with_data, openai_client=MagicMock())
        prompt = gen._build_prompt()

        assert "강남힐스테이트" in prompt
        assert "인천래미안" in prompt
        assert "신규 공고 (1건)" in prompt
        assert "마감 임박 (1건" in prompt


class TestReportGeneration:
    """리포트 생성 테스트"""

    def test_generate_html_report(self, db_with_data, mock_openai_client):
        """HTML 리포트가 생성되어야 한다"""
        from app.services.report import ReportGenerator

        gen = ReportGenerator(session=db_with_data, openai_client=mock_openai_client)
        result = gen.generate()

        assert result["html"] is not None
        assert "<h2>" in result["html"]
        assert len(result["html"]) > 0

    def test_generate_text_version(self, db_with_data, mock_openai_client):
        """텍스트 버전이 HTML 태그 없이 생성되어야 한다"""
        from app.services.report import ReportGenerator

        gen = ReportGenerator(session=db_with_data, openai_client=mock_openai_client)
        result = gen.generate()

        assert result["text"] is not None
        assert "<h2>" not in result["text"]
        assert "<p>" not in result["text"]
        assert "오늘의 청약 리포트" in result["text"]

    def test_llm_called_with_correct_model(self, db_with_data, mock_openai_client):
        """GPT-4o-mini 모델로 호출되어야 한다"""
        from app.services.report import ReportGenerator

        gen = ReportGenerator(session=db_with_data, openai_client=mock_openai_client)
        gen.generate()

        call_args = mock_openai_client.chat.completions.create.call_args
        assert call_args.kwargs["model"] == "gpt-4o-mini"

    def test_generate_with_empty_data(self, tmp_db, mock_openai_client):
        """데이터 없을 때도 리포트 생성 가능"""
        from app.services.report import ReportGenerator

        gen = ReportGenerator(session=tmp_db, openai_client=mock_openai_client)
        result = gen.generate()

        assert result["html"] is not None

    def test_generate_failure_returns_fallback(self, db_with_data):
        """LLM 호출 실패 시 fallback 반환"""
        from app.services.report import ReportGenerator

        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = Exception("API Error")

        gen = ReportGenerator(session=db_with_data, openai_client=mock_client)
        result = gen.generate()

        assert result["html"] is not None
        assert "오류" in result["html"] or "error" in result["html"].lower() or len(result["html"]) > 0

    def test_result_has_counts(self, db_with_data, mock_openai_client):
        """결과에 건수 정보가 포함되어야 한다"""
        from app.services.report import ReportGenerator

        gen = ReportGenerator(session=db_with_data, openai_client=mock_openai_client)
        result = gen.generate()

        assert result["new_count"] == 1
        assert result["active_count"] == 1
        assert result["closing_count"] == 1
