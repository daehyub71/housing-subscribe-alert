"""DB 모델 테스트 (TDD Red → Green)"""
import json
import pytest
from datetime import date, datetime


class TestTableCreation:
    """테이블 생성 테스트"""

    def test_all_tables_created(self, tmp_db):
        """3개 테이블이 생성되어야 한다"""
        from app.db.models import HousingAnnouncement, SendLog, DailyReport

        # 테이블 존재 확인 (쿼리 가능하면 테이블 존재)
        result = tmp_db.query(HousingAnnouncement).all()
        assert result == []
        result = tmp_db.query(SendLog).all()
        assert result == []
        result = tmp_db.query(DailyReport).all()
        assert result == []


class TestHousingAnnouncement:
    """분양 공고 CRUD 테스트"""

    def test_insert_announcement(self, tmp_db):
        """공고 INSERT가 정상 동작해야 한다"""
        from app.db.models import HousingAnnouncement

        ann = HousingAnnouncement(
            house_manage_no="2026000001",
            pblanc_no="2026000001",
            house_nm="테스트아파트",
            house_secd="01",
            house_secd_nm="APT",
            subscrpt_area_code="100",
            subscrpt_area_nm="서울",
            tot_suply_hshldco=500,
            rcrit_pblanc_de="2026-03-18",
            rcept_bgnde="2026-03-25",
            rcept_endde="2026-03-27",
            status="신규",
        )
        tmp_db.add(ann)
        tmp_db.commit()

        result = tmp_db.query(HousingAnnouncement).first()
        assert result.house_nm == "테스트아파트"
        assert result.tot_suply_hshldco == 500
        assert result.status == "신규"

    def test_unique_constraint(self, tmp_db):
        """house_manage_no + pblanc_no 중복 시 에러"""
        from app.db.models import HousingAnnouncement
        from sqlalchemy.exc import IntegrityError

        ann1 = HousingAnnouncement(
            house_manage_no="2026000001",
            pblanc_no="2026000001",
            house_nm="아파트1",
            status="신규",
        )
        ann2 = HousingAnnouncement(
            house_manage_no="2026000001",
            pblanc_no="2026000001",
            house_nm="아파트2",
            status="신규",
        )
        tmp_db.add(ann1)
        tmp_db.commit()
        tmp_db.add(ann2)

        with pytest.raises(IntegrityError):
            tmp_db.commit()

    def test_select_by_status(self, tmp_db):
        """상태별 조회가 동작해야 한다"""
        from app.db.models import HousingAnnouncement

        for status in ["신규", "접수중", "마감임박"]:
            ann = HousingAnnouncement(
                house_manage_no=f"20260000{status}",
                pblanc_no=f"20260000{status}",
                house_nm=f"{status}아파트",
                status=status,
            )
            tmp_db.add(ann)
        tmp_db.commit()

        closing = tmp_db.query(HousingAnnouncement).filter_by(status="마감임박").all()
        assert len(closing) == 1
        assert closing[0].house_nm == "마감임박아파트"

    def test_raw_data_json_storage(self, tmp_db):
        """raw_data에 JSON 문자열이 저장되어야 한다"""
        from app.db.models import HousingAnnouncement

        raw = {"key": "value", "nested": {"a": 1}}
        ann = HousingAnnouncement(
            house_manage_no="2026000099",
            pblanc_no="2026000099",
            house_nm="JSON테스트",
            raw_data=json.dumps(raw, ensure_ascii=False),
            status="신규",
        )
        tmp_db.add(ann)
        tmp_db.commit()

        result = tmp_db.query(HousingAnnouncement).first()
        parsed = json.loads(result.raw_data)
        assert parsed["key"] == "value"


class TestSendLog:
    """발송 이력 테스트"""

    def test_insert_send_log(self, tmp_db):
        """발송 이력 INSERT"""
        from app.db.models import SendLog

        log = SendLog(
            send_date=date.today(),
            channel="email",
            status="success",
            recipient_count=5,
            new_count=3,
            closing_count=1,
        )
        tmp_db.add(log)
        tmp_db.commit()

        result = tmp_db.query(SendLog).first()
        assert result.channel == "email"
        assert result.status == "success"
        assert result.recipient_count == 5


class TestDailyReport:
    """일간 리포트 테스트"""

    def test_insert_daily_report(self, tmp_db):
        """리포트 INSERT"""
        from app.db.models import DailyReport

        report = DailyReport(
            report_date=date.today(),
            html_content="<h1>테스트</h1>",
            text_content="테스트",
            excel_path="/output/test.xlsx",
        )
        tmp_db.add(report)
        tmp_db.commit()

        result = tmp_db.query(DailyReport).first()
        assert result.html_content == "<h1>테스트</h1>"

    def test_report_date_unique(self, tmp_db):
        """같은 날짜 리포트 중복 INSERT 시 에러"""
        from app.db.models import DailyReport
        from sqlalchemy.exc import IntegrityError

        today = date.today()
        r1 = DailyReport(report_date=today, html_content="1", text_content="1")
        r2 = DailyReport(report_date=today, html_content="2", text_content="2")
        tmp_db.add(r1)
        tmp_db.commit()
        tmp_db.add(r2)

        with pytest.raises(IntegrityError):
            tmp_db.commit()
