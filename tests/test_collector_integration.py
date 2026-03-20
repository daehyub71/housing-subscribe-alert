"""수집기 통합 테스트 — 실제 API 호출

실행: pytest tests/test_collector_integration.py -v -m integration
"""
import pytest
from app.utils.config import load_env_config


@pytest.mark.integration
class TestCollectorRealAPI:
    """실제 API 호출 통합 테스트"""

    def test_collect_real_apt_data(self, tmp_db):
        """실제 APT 분양 데이터 수집"""
        from app.collectors.housing import HousingCollector
        from app.db.models import HousingAnnouncement

        config = load_env_config()
        collector = HousingCollector(
            service_key=config.data_go_kr_service_key,
            per_page=10,  # 테스트이므로 적게
        )

        result = collector.collect(
            session=tmp_db,
            endpoints=["getAPTLttotPblancDetail"],
        )

        assert result["total_collected"] > 0
        assert result["errors"] == []

        # DB 확인
        count = tmp_db.query(HousingAnnouncement).count()
        assert count > 0

        # 첫 레코드 필드 확인
        first = tmp_db.query(HousingAnnouncement).first()
        assert first.house_manage_no is not None
        assert first.house_nm is not None
        assert first.status in ("신규", "접수중", "마감임박", "마감")
        print(f"\n수집 결과: {count}건")
        print(f"첫 번째: {first.house_nm} ({first.subscrpt_area_nm}) - {first.status}")
