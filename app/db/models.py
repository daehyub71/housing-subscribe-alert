"""SQLAlchemy ORM 모델"""
from datetime import date, datetime

from sqlalchemy import (
    Column, Integer, String, Text, Date, DateTime,
    UniqueConstraint,
)
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class HousingAnnouncement(Base):
    """분양 공고 정보"""
    __tablename__ = "housing_announcements"

    id = Column(Integer, primary_key=True, autoincrement=True)
    house_manage_no = Column(String(20))
    pblanc_no = Column(String(20))
    house_nm = Column(String(200))
    house_secd = Column(String(10))
    house_secd_nm = Column(String(50))
    house_dtl_secd = Column(String(10))
    house_dtl_secd_nm = Column(String(50))
    subscrpt_area_code = Column(String(10))
    subscrpt_area_nm = Column(String(50))
    hssply_adres = Column(String(500))
    hssply_zip = Column(String(10))
    tot_suply_hshldco = Column(Integer)
    rcrit_pblanc_de = Column(String(10))
    rcept_bgnde = Column(String(10))
    rcept_endde = Column(String(10))
    spsply_rcept_bgnde = Column(String(10))
    spsply_rcept_endde = Column(String(10))
    przwner_presnatn_de = Column(String(10))
    cntrct_cncls_bgnde = Column(String(10))
    cntrct_cncls_endde = Column(String(10))
    mvn_prearnge_ym = Column(String(10))
    cnstrct_entrps_nm = Column(String(200))
    bsns_mby_nm = Column(String(200))
    mdhs_telno = Column(String(50))
    hmpg_adres = Column(String(500))
    pblanc_url = Column(String(500))
    parcprc_uls_at = Column(String(5))
    speclt_rdn_earth_at = Column(String(5))
    api_endpoint = Column(String(100))
    raw_data = Column(Text)
    status = Column(String(20))
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    __table_args__ = (
        UniqueConstraint("house_manage_no", "pblanc_no", name="uq_manage_pblanc"),
    )


class SendLog(Base):
    """발송 이력"""
    __tablename__ = "send_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    send_date = Column(Date)
    channel = Column(String(20))
    status = Column(String(20))
    recipient_count = Column(Integer)
    new_count = Column(Integer)
    closing_count = Column(Integer)
    error_message = Column(Text)
    created_at = Column(DateTime, default=datetime.now)


class DailyReport(Base):
    """일간 리포트 캐시"""
    __tablename__ = "daily_reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    report_date = Column(Date, unique=True)
    html_content = Column(Text)
    text_content = Column(Text)
    excel_path = Column(String(500))
    created_at = Column(DateTime, default=datetime.now)
