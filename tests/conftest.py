"""공통 테스트 fixture"""
import pytest
from datetime import date
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


@pytest.fixture
def tmp_db(tmp_path):
    """임시 SQLite DB 엔진 + 테이블 생성"""
    from app.db.models import Base

    db_path = tmp_path / "test.db"
    engine = create_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()
    engine.dispose()


@pytest.fixture
def sample_announcement_data():
    """샘플 분양 공고 데이터 (API 응답 형태)"""
    return {
        "HOUSE_MANAGE_NO": "2026000063",
        "PBLANC_NO": "2026000063",
        "HOUSE_NM": "테스트아파트",
        "HOUSE_SECD": "01",
        "HOUSE_SECD_NM": "APT",
        "HOUSE_DTL_SECD": "01",
        "HOUSE_DTL_SECD_NM": "민영",
        "SUBSCRPT_AREA_CODE": "100",
        "SUBSCRPT_AREA_CODE_NM": "서울",
        "HSSPLY_ADRES": "서울특별시 강남구 테스트로 123",
        "HSSPLY_ZIP": "06000",
        "TOT_SUPLY_HSHLDCO": 500,
        "RCRIT_PBLANC_DE": "2026-03-18",
        "RCEPT_BGNDE": "2026-03-25",
        "RCEPT_ENDDE": "2026-03-27",
        "SPSPLY_RCEPT_BGNDE": "2026-03-24",
        "SPSPLY_RCEPT_ENDDE": "2026-03-24",
        "PRZWNER_PRESNATN_DE": "2026-04-03",
        "CNTRCT_CNCLS_BGNDE": "2026-04-15",
        "CNTRCT_CNCLS_ENDDE": "2026-04-17",
        "MVN_PREARNGE_YM": "202804",
        "CNSTRCT_ENTRPS_NM": "테스트건설",
        "BSNS_MBY_NM": "테스트신탁",
        "MDHS_TELNO": "021234567",
        "HMPG_ADRES": "https://test.com",
        "PBLANC_URL": "https://applyhome.co.kr/test",
        "PARCPRC_ULS_AT": "Y",
        "SPECLT_RDN_EARTH_AT": "N",
    }


@pytest.fixture
def sample_announcements(sample_announcement_data):
    """여러 개의 샘플 공고"""
    items = [sample_announcement_data.copy()]
    # 두 번째 공고: 마감 임박
    item2 = sample_announcement_data.copy()
    item2["HOUSE_MANAGE_NO"] = "2026000064"
    item2["PBLANC_NO"] = "2026000064"
    item2["HOUSE_NM"] = "마감임박아파트"
    item2["RCEPT_ENDDE"] = str(date.today())
    items.append(item2)
    # 세 번째 공고: 이미 마감
    item3 = sample_announcement_data.copy()
    item3["HOUSE_MANAGE_NO"] = "2026000065"
    item3["PBLANC_NO"] = "2026000065"
    item3["HOUSE_NM"] = "마감아파트"
    item3["RCEPT_ENDDE"] = "2025-01-01"
    items.append(item3)
    return items
