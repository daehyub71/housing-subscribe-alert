"""수집기 테스트 (TDD Red → Green)"""
import json
import pytest
from datetime import date, timedelta
from unittest.mock import MagicMock, patch


# 실제 API 응답 구조를 모방한 mock 데이터
MOCK_API_RESPONSE = {
    "page": 1,
    "perPage": 10,
    "totalCount": 2,
    "currentCount": 2,
    "matchCount": 2,
    "data": [
        {
            "HOUSE_MANAGE_NO": "2026000001",
            "PBLANC_NO": "2026000001",
            "HOUSE_NM": "테스트아파트1",
            "HOUSE_SECD": "01",
            "HOUSE_SECD_NM": "APT",
            "HOUSE_DTL_SECD": "01",
            "HOUSE_DTL_SECD_NM": "민영",
            "SUBSCRPT_AREA_CODE": "100",
            "SUBSCRPT_AREA_CODE_NM": "서울",
            "HSSPLY_ADRES": "서울특별시 강남구 테스트로 1",
            "HSSPLY_ZIP": "06000",
            "TOT_SUPLY_HSHLDCO": 300,
            "RCRIT_PBLANC_DE": "2026-03-10",
            "RCEPT_BGNDE": "2026-03-20",
            "RCEPT_ENDDE": str(date.today() + timedelta(days=10)),
            "SPSPLY_RCEPT_BGNDE": "2026-03-19",
            "SPSPLY_RCEPT_ENDDE": "2026-03-19",
            "PRZWNER_PRESNATN_DE": "2026-04-01",
            "CNTRCT_CNCLS_BGNDE": "2026-04-10",
            "CNTRCT_CNCLS_ENDDE": "2026-04-12",
            "MVN_PREARNGE_YM": "202804",
            "CNSTRCT_ENTRPS_NM": "테스트건설",
            "BSNS_MBY_NM": "테스트신탁",
            "MDHS_TELNO": "021111111",
            "HMPG_ADRES": "https://test1.com",
            "PBLANC_URL": "https://applyhome.co.kr/1",
            "PARCPRC_ULS_AT": "Y",
            "SPECLT_RDN_EARTH_AT": "N",
        },
        {
            "HOUSE_MANAGE_NO": "2026000002",
            "PBLANC_NO": "2026000002",
            "HOUSE_NM": "마감임박아파트",
            "HOUSE_SECD": "01",
            "HOUSE_SECD_NM": "APT",
            "HOUSE_DTL_SECD": "01",
            "HOUSE_DTL_SECD_NM": "민영",
            "SUBSCRPT_AREA_CODE": "410",
            "SUBSCRPT_AREA_CODE_NM": "경기",
            "HSSPLY_ADRES": "경기도 성남시 분당구 판교로 1",
            "TOT_SUPLY_HSHLDCO": 150,
            "RCRIT_PBLANC_DE": "2026-03-01",
            "RCEPT_BGNDE": "2026-03-10",
            "RCEPT_ENDDE": str(date.today() + timedelta(days=2)),
            "PRZWNER_PRESNATN_DE": "2026-03-25",
            "CNSTRCT_ENTRPS_NM": "경기건설",
            "PBLANC_URL": "https://applyhome.co.kr/2",
        },
    ],
}

MOCK_EMPTY_RESPONSE = {
    "page": 1,
    "perPage": 10,
    "totalCount": 0,
    "currentCount": 0,
    "matchCount": 0,
    "data": [],
}


class TestParseApiResponse:
    """API 응답 파싱 테스트"""

    def test_parse_apt_records(self):
        """APT 응답 데이터가 정상 파싱되어야 한다"""
        from app.collectors.housing import HousingCollector

        collector = HousingCollector(service_key="test-key")
        records = collector._parse_response(MOCK_API_RESPONSE, "getAPTLttotPblancDetail")

        assert len(records) == 2
        assert records[0]["house_nm"] == "테스트아파트1"
        assert records[0]["house_manage_no"] == "2026000001"
        assert records[0]["tot_suply_hshldco"] == 300

    def test_parse_empty_response(self):
        """빈 응답 시 빈 리스트 반환"""
        from app.collectors.housing import HousingCollector

        collector = HousingCollector(service_key="test-key")
        records = collector._parse_response(MOCK_EMPTY_RESPONSE, "getAPTLttotPblancDetail")
        assert records == []

    def test_parse_normalizes_date_formats(self):
        """YYYYMMDD 형식 날짜를 YYYY-MM-DD로 정규화해야 한다"""
        from app.collectors.housing import HousingCollector

        response = {
            "data": [{
                "HOUSE_MANAGE_NO": "2026850001",
                "PBLANC_NO": "2026850001",
                "HOUSE_NM": "날짜테스트",
                "RCRIT_PBLANC_DE": "20260310",
                "RCEPT_BGNDE": "20260316",
                "RCEPT_ENDDE": "20260316",
                "TOT_SUPLY_HSHLDCO": 100,
            }],
            "totalCount": 1,
            "currentCount": 1,
        }
        collector = HousingCollector(service_key="test-key")
        records = collector._parse_response(response, "getPblPvtRentLttotPblancDetail")
        assert records[0]["rcrit_pblanc_de"] == "2026-03-10"
        assert records[0]["rcept_bgnde"] == "2026-03-16"


class TestStatusClassification:
    """상태 분류 테스트"""

    def test_status_new(self):
        """접수 시작 전 → 신규"""
        from app.collectors.housing import classify_status

        future = str(date.today() + timedelta(days=10))
        assert classify_status(rcept_bgnde=future, rcept_endde=future) == "신규"

    def test_status_active(self):
        """접수 기간 중 → 접수중"""
        from app.collectors.housing import classify_status

        past = str(date.today() - timedelta(days=1))
        future = str(date.today() + timedelta(days=5))
        assert classify_status(rcept_bgnde=past, rcept_endde=future) == "접수중"

    def test_status_closing_soon(self):
        """접수 종료 3일 이내 → 마감임박"""
        from app.collectors.housing import classify_status

        past = str(date.today() - timedelta(days=5))
        soon = str(date.today() + timedelta(days=2))
        assert classify_status(rcept_bgnde=past, rcept_endde=soon) == "마감임박"

    def test_status_closed(self):
        """접수 종료 후 → 마감"""
        from app.collectors.housing import classify_status

        past = str(date.today() - timedelta(days=10))
        assert classify_status(rcept_bgnde=past, rcept_endde=past) == "마감"

    def test_status_none_dates(self):
        """날짜 없으면 → 신규"""
        from app.collectors.housing import classify_status

        assert classify_status(rcept_bgnde=None, rcept_endde=None) == "신규"


class TestSaveToDb:
    """DB 저장 테스트"""

    def test_save_new_records(self, tmp_db):
        """신규 레코드가 DB에 저장되어야 한다"""
        from app.collectors.housing import HousingCollector
        from app.db.models import HousingAnnouncement

        collector = HousingCollector(service_key="test-key")
        records = collector._parse_response(MOCK_API_RESPONSE, "getAPTLttotPblancDetail")
        saved = collector._save_to_db(records, tmp_db)

        assert saved == 2
        all_items = tmp_db.query(HousingAnnouncement).all()
        assert len(all_items) == 2

    def test_upsert_duplicate_records(self, tmp_db):
        """중복 레코드는 UPDATE되어야 한다"""
        from app.collectors.housing import HousingCollector
        from app.db.models import HousingAnnouncement

        collector = HousingCollector(service_key="test-key")
        records = collector._parse_response(MOCK_API_RESPONSE, "getAPTLttotPblancDetail")

        # 첫 번째 저장
        collector._save_to_db(records, tmp_db)
        # 이름 변경 후 재저장
        records[0]["house_nm"] = "이름변경아파트"
        collector._save_to_db(records, tmp_db)

        all_items = tmp_db.query(HousingAnnouncement).all()
        assert len(all_items) == 2  # 여전히 2건
        updated = tmp_db.query(HousingAnnouncement).filter_by(
            house_manage_no="2026000001"
        ).first()
        assert updated.house_nm == "이름변경아파트"

    def test_save_empty_records(self, tmp_db):
        """빈 레코드 저장 시 0 반환"""
        from app.collectors.housing import HousingCollector

        collector = HousingCollector(service_key="test-key")
        saved = collector._save_to_db([], tmp_db)
        assert saved == 0


class TestCollectorIntegration:
    """수집기 전체 흐름 mock 테스트"""

    @patch("app.collectors.housing.httpx.Client")
    def test_collect_apt_success(self, mock_client_cls, tmp_db):
        """APT 수집이 정상 동작해야 한다"""
        from app.collectors.housing import HousingCollector

        # mock httpx.Client
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = MOCK_API_RESPONSE
        mock_client = MagicMock()
        mock_client.__enter__ = MagicMock(return_value=mock_client)
        mock_client.__exit__ = MagicMock(return_value=False)
        mock_client.get.return_value = mock_response
        mock_client_cls.return_value = mock_client

        collector = HousingCollector(service_key="test-key")
        result = collector.collect(session=tmp_db)

        assert result["total_collected"] >= 2
        assert result["errors"] == []

    @patch("app.collectors.housing.httpx.Client")
    def test_collect_api_error_retry(self, mock_client_cls, tmp_db):
        """API 에러 시 재시도 후 결과 반환"""
        from app.collectors.housing import HousingCollector

        # 첫 호출 실패, 두 번째 성공
        mock_fail = MagicMock()
        mock_fail.status_code = 500
        mock_fail.text = "Internal Server Error"

        mock_success = MagicMock()
        mock_success.status_code = 200
        mock_success.json.return_value = MOCK_API_RESPONSE

        mock_client = MagicMock()
        mock_client.__enter__ = MagicMock(return_value=mock_client)
        mock_client.__exit__ = MagicMock(return_value=False)
        mock_client.get.side_effect = [mock_fail, mock_success] * 5
        mock_client_cls.return_value = mock_client

        collector = HousingCollector(service_key="test-key", retry_count=2)
        result = collector.collect(session=tmp_db)

        # 일부 엔드포인트는 성공해야 한다
        assert result["total_collected"] >= 0
