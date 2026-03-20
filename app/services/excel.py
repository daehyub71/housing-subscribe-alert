"""엑셀 파일 생성기"""
import logging
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from app.db.models import HousingAnnouncement

logger = logging.getLogger(__name__)

HEADERS = [
    "단지명", "지역", "공급유형", "상세구분", "공급세대수",
    "모집공고일", "접수시작일", "접수종료일", "당첨발표일",
    "시공사", "문의처", "상태",
]

HEADER_FONT = Font(bold=True, color="FFFFFF")
HEADER_FILL = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
RED_FONT = Font(color="FF0000", bold=True)

SHEET_CONFIG = [
    ("신규 공고", "신규"),
    ("접수 중", "접수중"),
    ("마감 임박", "마감임박"),
]


def _row_from_announcement(ann: HousingAnnouncement) -> list:
    """ORM 객체 → 엑셀 행 데이터"""
    return [
        ann.house_nm,
        ann.subscrpt_area_nm,
        ann.house_secd_nm,
        ann.house_dtl_secd_nm,
        ann.tot_suply_hshldco,
        ann.rcrit_pblanc_de,
        ann.rcept_bgnde,
        ann.rcept_endde,
        ann.przwner_presnatn_de,
        ann.cnstrct_entrps_nm,
        ann.mdhs_telno,
        ann.status,
    ]


class ExcelBuilder:
    """청약 정보 엑셀 파일 생성기"""

    def __init__(self, session):
        self.session = session

    def _query_by_status(self, status: str) -> list[HousingAnnouncement]:
        """상태별 공고 조회"""
        return (
            self.session.query(HousingAnnouncement)
            .filter_by(status=status)
            .order_by(HousingAnnouncement.rcept_endde)
            .all()
        )

    def _write_sheet(self, wb: Workbook, sheet_name: str, status: str, is_closing: bool = False):
        """시트 생성 + 데이터 작성"""
        ws = wb.create_sheet(title=sheet_name)

        # 헤더
        for col, header in enumerate(HEADERS, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = HEADER_FONT
            cell.fill = HEADER_FILL
            cell.alignment = Alignment(horizontal="center")

        # 헤더 고정
        ws.freeze_panes = "A2"

        # 데이터
        items = self._query_by_status(status)
        for row_idx, ann in enumerate(items, 2):
            row_data = _row_from_announcement(ann)
            for col, value in enumerate(row_data, 1):
                cell = ws.cell(row=row_idx, column=col, value=value)
                if is_closing:
                    cell.font = RED_FONT

        # 자동 열 너비
        for col in range(1, len(HEADERS) + 1):
            max_len = len(str(HEADERS[col - 1]))
            for row in range(2, ws.max_row + 1):
                val = ws.cell(row=row, column=col).value
                if val:
                    max_len = max(max_len, len(str(val)))
            ws.column_dimensions[get_column_letter(col)].width = min(max_len + 4, 40)

    def build(self, output_dir: Path | str | None = None, target_date: date | None = None) -> Path:
        """엑셀 파일 생성"""
        if target_date is None:
            target_date = date.today()
        if output_dir is None:
            output_dir = Path("output") / target_date.isoformat()

        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        wb = Workbook()
        # 기본 시트 제거
        wb.remove(wb.active)

        for sheet_name, status in SHEET_CONFIG:
            is_closing = (status == "마감임박")
            self._write_sheet(wb, sheet_name, status, is_closing=is_closing)

        filename = f"청약정보_{target_date.isoformat()}.xlsx"
        filepath = output_dir / filename
        wb.save(filepath)

        logger.info(f"엑셀 저장: {filepath}")
        return filepath
