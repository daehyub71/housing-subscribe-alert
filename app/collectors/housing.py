"""청약홈 분양정보 수집기"""
import json
import logging
import re
import time
from datetime import date, timedelta
from urllib.parse import unquote

import httpx

from app.db.models import HousingAnnouncement

logger = logging.getLogger(__name__)

BASE_URL = "https://api.odcloud.kr/api/ApplyhomeInfoDetailSvc/v1"

# 수집 대상 엔드포인트 (APT 중심)
ENDPOINTS = [
    "getAPTLttotPblancDetail",
    "getRemndrLttotPblancDetail",
]

# API 필드 → DB 컬럼 매핑 (소문자 변환)
FIELD_MAP = {
    "HOUSE_MANAGE_NO": "house_manage_no",
    "PBLANC_NO": "pblanc_no",
    "HOUSE_NM": "house_nm",
    "HOUSE_SECD": "house_secd",
    "HOUSE_SECD_NM": "house_secd_nm",
    "HOUSE_DTL_SECD": "house_dtl_secd",
    "HOUSE_DTL_SECD_NM": "house_dtl_secd_nm",
    "HOUSE_DETAIL_SECD": "house_dtl_secd",       # 공공임대 변형
    "HOUSE_DETAIL_SECD_NM": "house_dtl_secd_nm",  # 공공임대 변형
    "SUBSCRPT_AREA_CODE": "subscrpt_area_code",
    "SUBSCRPT_AREA_CODE_NM": "subscrpt_area_nm",
    "HSSPLY_ADRES": "hssply_adres",
    "HSSPLY_ZIP": "hssply_zip",
    "TOT_SUPLY_HSHLDCO": "tot_suply_hshldco",
    "RCRIT_PBLANC_DE": "rcrit_pblanc_de",
    "RCEPT_BGNDE": "rcept_bgnde",
    "RCEPT_ENDDE": "rcept_endde",
    "SPSPLY_RCEPT_BGNDE": "spsply_rcept_bgnde",
    "SPSPLY_RCEPT_ENDDE": "spsply_rcept_endde",
    "SUBSCRPT_RCEPT_BGNDE": "rcept_bgnde",       # 무순위 등
    "SUBSCRPT_RCEPT_ENDDE": "rcept_endde",        # 무순위 등
    "PRZWNER_PRESNATN_DE": "przwner_presnatn_de",
    "CNTRCT_CNCLS_BGNDE": "cntrct_cncls_bgnde",
    "CNTRCT_CNCLS_ENDDE": "cntrct_cncls_endde",
    "MVN_PREARNGE_YM": "mvn_prearnge_ym",
    "CNSTRCT_ENTRPS_NM": "cnstrct_entrps_nm",
    "BSNS_MBY_NM": "bsns_mby_nm",
    "MDHS_TELNO": "mdhs_telno",
    "HMPG_ADRES": "hmpg_adres",
    "PBLANC_URL": "pblanc_url",
    "PARCPRC_ULS_AT": "parcprc_uls_at",
    "SPECLT_RDN_EARTH_AT": "speclt_rdn_earth_at",
}

# 날짜 필드 목록 (정규화 대상)
DATE_FIELDS = {
    "rcrit_pblanc_de", "rcept_bgnde", "rcept_endde",
    "spsply_rcept_bgnde", "spsply_rcept_endde",
    "przwner_presnatn_de", "cntrct_cncls_bgnde", "cntrct_cncls_endde",
}


def normalize_date(value: str | None) -> str | None:
    """YYYYMMDD → YYYY-MM-DD 정규화"""
    if not value or not isinstance(value, str):
        return None
    value = value.strip()
    if not value:
        return None
    # 이미 YYYY-MM-DD 형식
    if re.match(r"^\d{4}-\d{2}-\d{2}$", value):
        return value
    # YYYYMMDD 형식
    if re.match(r"^\d{8}$", value):
        return f"{value[:4]}-{value[4:6]}-{value[6:8]}"
    return value


def classify_status(
    rcept_bgnde: str | None,
    rcept_endde: str | None,
    closing_soon_days: int = 3,
) -> str:
    """접수일 기준 상태 분류"""
    today = date.today()

    if not rcept_bgnde or not rcept_endde:
        return "신규"

    try:
        start = date.fromisoformat(rcept_bgnde)
        end = date.fromisoformat(rcept_endde)
    except (ValueError, TypeError):
        return "신규"

    if today < start:
        return "신규"
    elif today > end:
        return "마감"
    elif (end - today).days <= closing_soon_days:
        return "마감임박"
    else:
        return "접수중"


class HousingCollector:
    """청약홈 분양정보 수집기"""

    def __init__(
        self,
        service_key: str,
        per_page: int = 100,
        timeout: int = 30,
        retry_count: int = 3,
        closing_soon_days: int = 3,
    ):
        # 서비스 키 URL 디코딩 (이중 인코딩 방지)
        if "%" in service_key:
            service_key = unquote(service_key)
        self.service_key = service_key
        self.per_page = per_page
        self.timeout = timeout
        self.retry_count = retry_count
        self.closing_soon_days = closing_soon_days

    def _call_api(self, endpoint: str, page: int = 1, client: httpx.Client | None = None) -> dict | None:
        """API 호출 + 재시도"""
        url = f"{BASE_URL}/{endpoint}"
        params = {
            "page": page,
            "perPage": self.per_page,
            "returnType": "JSON",
            "serviceKey": self.service_key,
        }

        for attempt in range(self.retry_count):
            try:
                if client:
                    resp = client.get(url, params=params)
                else:
                    with httpx.Client(timeout=self.timeout) as c:
                        resp = c.get(url, params=params)

                if resp.status_code == 200:
                    return resp.json()
                else:
                    logger.warning(
                        f"[{endpoint}] HTTP {resp.status_code} (시도 {attempt+1}/{self.retry_count})"
                    )
            except Exception as e:
                logger.warning(
                    f"[{endpoint}] 요청 실패 (시도 {attempt+1}/{self.retry_count}): {e}"
                )

            if attempt < self.retry_count - 1:
                time.sleep(1 * (attempt + 1))

        return None

    def _parse_response(self, response: dict, endpoint: str) -> list[dict]:
        """API 응답 → DB 레코드 리스트로 파싱"""
        data = response.get("data", [])
        if not data:
            return []

        records = []
        for item in data:
            record = {}
            for api_field, db_field in FIELD_MAP.items():
                if api_field in item:
                    value = item[api_field]
                    # 날짜 정규화
                    if db_field in DATE_FIELDS:
                        value = normalize_date(str(value) if value is not None else None)
                    record[db_field] = value

            # 상태 분류
            record["status"] = classify_status(
                record.get("rcept_bgnde"),
                record.get("rcept_endde"),
                self.closing_soon_days,
            )
            record["api_endpoint"] = endpoint
            record["raw_data"] = json.dumps(item, ensure_ascii=False)

            records.append(record)

        return records

    def _save_to_db(self, records: list[dict], session) -> int:
        """레코드를 DB에 UPSERT"""
        if not records:
            return 0

        saved = 0
        for record in records:
            manage_no = record.get("house_manage_no")
            pblanc_no = record.get("pblanc_no")

            if not manage_no or not pblanc_no:
                continue

            existing = session.query(HousingAnnouncement).filter_by(
                house_manage_no=manage_no,
                pblanc_no=pblanc_no,
            ).first()

            if existing:
                # UPDATE
                for key, value in record.items():
                    if key not in ("raw_data",) or value is not None:
                        setattr(existing, key, value)
            else:
                # INSERT
                ann = HousingAnnouncement(**record)
                session.add(ann)

            saved += 1

        session.commit()
        return saved

    def collect(self, session, endpoints: list[str] | None = None) -> dict:
        """전체 수집 실행"""
        if endpoints is None:
            endpoints = ENDPOINTS

        total_collected = 0
        errors = []

        with httpx.Client(timeout=self.timeout) as client:
            for endpoint in endpoints:
                logger.info(f"[{endpoint}] 수집 시작")

                page = 1
                endpoint_total = 0

                while True:
                    response = self._call_api(endpoint, page=page, client=client)
                    if response is None:
                        errors.append(f"[{endpoint}] page={page} 호출 실패")
                        break

                    records = self._parse_response(response, endpoint)
                    if not records:
                        break

                    saved = self._save_to_db(records, session)
                    endpoint_total += saved

                    # 다음 페이지 확인
                    total_count = response.get("totalCount", 0)
                    current_count = response.get("currentCount", 0)
                    if page * self.per_page >= total_count or current_count == 0:
                        break
                    page += 1

                logger.info(f"[{endpoint}] 수집 완료: {endpoint_total}건")
                total_collected += endpoint_total

        logger.info(f"전체 수집 완료: {total_collected}건")
        return {
            "total_collected": total_collected,
            "errors": errors,
        }
