"""엑셀 생성기 테스트 (TDD Red → Green)"""
import pytest
from datetime import date
from pathlib import Path
from openpyxl import load_workbook

from app.db.models import HousingAnnouncement


@pytest.fixture
def db_with_data(tmp_db):
    """상태별 공고가 들어있는 DB"""
    items = [
        HousingAnnouncement(
            house_manage_no="2026000001", pblanc_no="2026000001",
            house_nm="신규아파트", house_secd_nm="APT", house_dtl_secd_nm="민영",
            subscrpt_area_nm="서울", hssply_adres="서울시 강남구",
            tot_suply_hshldco=300, rcrit_pblanc_de="2026-03-18",
            rcept_bgnde="2026-04-01", rcept_endde="2026-04-05",
            przwner_presnatn_de="2026-04-15", cnstrct_entrps_nm="테스트건설",
            mdhs_telno="021111111", status="신규",
        ),
        HousingAnnouncement(
            house_manage_no="2026000002", pblanc_no="2026000002",
            house_nm="접수중아파트", house_secd_nm="APT", house_dtl_secd_nm="민영",
            subscrpt_area_nm="경기", hssply_adres="경기도 성남시",
            tot_suply_hshldco=500, rcrit_pblanc_de="2026-03-10",
            rcept_bgnde="2026-03-15", rcept_endde="2026-04-10",
            przwner_presnatn_de="2026-04-20", cnstrct_entrps_nm="경기건설",
            status="접수중",
        ),
        HousingAnnouncement(
            house_manage_no="2026000003", pblanc_no="2026000003",
            house_nm="마감임박아파트", house_secd_nm="APT", house_dtl_secd_nm="국민",
            subscrpt_area_nm="인천", hssply_adres="인천시 중구",
            tot_suply_hshldco=200, rcrit_pblanc_de="2026-03-05",
            rcept_bgnde="2026-03-10", rcept_endde="2026-03-22",
            przwner_presnatn_de="2026-04-01", cnstrct_entrps_nm="인천건설",
            status="마감임박",
        ),
        HousingAnnouncement(
            house_manage_no="2026000004", pblanc_no="2026000004",
            house_nm="마감아파트", house_secd_nm="APT",
            subscrpt_area_nm="부산", tot_suply_hshldco=100,
            rcept_endde="2025-12-31", status="마감",
        ),
    ]
    for item in items:
        tmp_db.add(item)
    tmp_db.commit()
    return tmp_db


class TestExcelBuilder:
    """엑셀 생성기 테스트"""

    def test_creates_xlsx_file(self, db_with_data, tmp_path):
        """xlsx 파일이 생성되어야 한다"""
        from app.services.excel import ExcelBuilder

        builder = ExcelBuilder(session=db_with_data)
        path = builder.build(output_dir=tmp_path)

        assert path.exists()
        assert path.suffix == ".xlsx"

    def test_filename_pattern(self, db_with_data, tmp_path):
        """파일명이 청약정보_YYYY-MM-DD.xlsx 패턴이어야 한다"""
        from app.services.excel import ExcelBuilder

        builder = ExcelBuilder(session=db_with_data)
        path = builder.build(output_dir=tmp_path)

        today = date.today().isoformat()
        assert path.name == f"청약정보_{today}.xlsx"

    def test_has_three_sheets(self, db_with_data, tmp_path):
        """3개 시트(신규/접수중/마감임박)가 존재해야 한다"""
        from app.services.excel import ExcelBuilder

        builder = ExcelBuilder(session=db_with_data)
        path = builder.build(output_dir=tmp_path)

        wb = load_workbook(path)
        assert "신규 공고" in wb.sheetnames
        assert "접수 중" in wb.sheetnames
        assert "마감 임박" in wb.sheetnames

    def test_sheet_headers(self, db_with_data, tmp_path):
        """각 시트 첫 행이 헤더여야 한다"""
        from app.services.excel import ExcelBuilder

        builder = ExcelBuilder(session=db_with_data)
        path = builder.build(output_dir=tmp_path)

        wb = load_workbook(path)
        ws = wb["신규 공고"]
        headers = [cell.value for cell in ws[1]]
        assert "단지명" in headers
        assert "지역" in headers
        assert "공급세대수" in headers

    def test_new_sheet_data(self, db_with_data, tmp_path):
        """신규 시트에 신규 공고 데이터가 있어야 한다"""
        from app.services.excel import ExcelBuilder

        builder = ExcelBuilder(session=db_with_data)
        path = builder.build(output_dir=tmp_path)

        wb = load_workbook(path)
        ws = wb["신규 공고"]
        # 2행(첫 데이터 행)에 단지명 확인
        data_rows = list(ws.iter_rows(min_row=2, values_only=True))
        names = [row[0] for row in data_rows]
        assert "신규아파트" in names

    def test_closing_soon_sheet(self, db_with_data, tmp_path):
        """마감 임박 시트에 해당 데이터가 있어야 한다"""
        from app.services.excel import ExcelBuilder

        builder = ExcelBuilder(session=db_with_data)
        path = builder.build(output_dir=tmp_path)

        wb = load_workbook(path)
        ws = wb["마감 임박"]
        data_rows = list(ws.iter_rows(min_row=2, values_only=True))
        names = [row[0] for row in data_rows]
        assert "마감임박아파트" in names

    def test_closing_soon_red_highlight(self, db_with_data, tmp_path):
        """마감 임박 행에 빨간 강조가 적용되어야 한다"""
        from app.services.excel import ExcelBuilder

        builder = ExcelBuilder(session=db_with_data)
        path = builder.build(output_dir=tmp_path)

        wb = load_workbook(path)
        ws = wb["마감 임박"]
        # 데이터 행이 있으면 폰트 색상 확인
        if ws.max_row >= 2:
            cell = ws.cell(row=2, column=1)
            assert cell.font.color is not None

    def test_header_freeze(self, db_with_data, tmp_path):
        """헤더 행이 고정(freeze_panes)되어야 한다"""
        from app.services.excel import ExcelBuilder

        builder = ExcelBuilder(session=db_with_data)
        path = builder.build(output_dir=tmp_path)

        wb = load_workbook(path)
        ws = wb["신규 공고"]
        assert ws.freeze_panes == "A2"

    def test_empty_data(self, tmp_db, tmp_path):
        """데이터 없을 때 빈 시트로 생성"""
        from app.services.excel import ExcelBuilder

        builder = ExcelBuilder(session=tmp_db)
        path = builder.build(output_dir=tmp_path)

        wb = load_workbook(path)
        assert len(wb.sheetnames) == 3
        ws = wb["신규 공고"]
        assert ws.max_row == 1  # 헤더만
