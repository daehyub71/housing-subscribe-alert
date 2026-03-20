"""Phase 0: 청약홈 분양정보 API 탐색 스크립트

공공데이터포털 API 실제 호출 → 응답 구조 확인
"""
import json
import os
import sys
from urllib.parse import unquote

import httpx
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://api.odcloud.kr/api/ApplyhomeInfoDetailSvc/v1"
SERVICE_KEY = os.getenv("DATA_GO_KR_SERVICE_KEY", "")

# 서비스 키 URL 디코딩 (이중 인코딩 방지)
if "%" in SERVICE_KEY:
    SERVICE_KEY = unquote(SERVICE_KEY)

ENDPOINTS = {
    "APT 분양 상세": "/getAPTLttotPblancDetail",
    "APT 주택형별": "/getAPTLttotPblancMdl",
    "오피스텔/도시형 상세": "/getUrbtyOfctlLttotPblancDetail",
    "무순위/잔여 상세": "/getRemndrLttotPblancDetail",
    "공공지원 민간임대 상세": "/getPblPvtRentLttotPblancDetail",
    "임의공급 상세": "/getOPTLttotPblancDetail",
}


def call_api(endpoint_path: str, per_page: int = 5, page: int = 1, **extra_params):
    """API 호출"""
    params = {
        "page": page,
        "perPage": per_page,
        "returnType": "JSON",
        "serviceKey": SERVICE_KEY,
    }
    params.update(extra_params)

    url = BASE_URL + endpoint_path
    print(f"\n{'='*60}")
    print(f"URL: {url}")
    print(f"Params: page={page}, perPage={per_page}")

    with httpx.Client(timeout=30) as client:
        resp = client.get(url, params=params)
        print(f"Status: {resp.status_code}")

        if resp.status_code != 200:
            print(f"Error: {resp.text[:500]}")
            return None

        data = resp.json()
        return data


def explore_endpoint(name: str, path: str):
    """엔드포인트 탐색: 응답 구조 + 샘플 데이터"""
    print(f"\n{'#'*60}")
    print(f"# {name}")
    print(f"# {path}")
    print(f"{'#'*60}")

    result = call_api(path, per_page=3)
    if result is None:
        return

    # 메타 정보
    print(f"\n[메타 정보]")
    print(f"  totalCount: {result.get('totalCount', 'N/A')}")
    print(f"  currentCount: {result.get('currentCount', 'N/A')}")
    print(f"  matchCount: {result.get('matchCount', 'N/A')}")
    print(f"  page: {result.get('page', 'N/A')}")
    print(f"  perPage: {result.get('perPage', 'N/A')}")

    # 데이터 필드 분석
    records = result.get("data", [])
    if not records:
        print("\n  [데이터 없음]")
        return

    print(f"\n[필드 목록] ({len(records)}건 중 첫 번째 레코드)")
    first = records[0]
    for i, (key, val) in enumerate(first.items(), 1):
        val_str = str(val)[:60] if val is not None else "null"
        val_type = type(val).__name__
        print(f"  {i:3d}. {key:45s} ({val_type:6s}) = {val_str}")

    # 전체 JSON 저장
    output_name = path.strip("/").replace("/", "_")
    output_path = f"scripts/api_response_{output_name}.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"\n  → 응답 저장: {output_path}")

    return records


def main():
    print("=" * 60)
    print("청약홈 분양정보 API 탐색")
    print(f"서비스 키: {SERVICE_KEY[:20]}...")
    print("=" * 60)

    if not SERVICE_KEY:
        print("ERROR: DATA_GO_KR_SERVICE_KEY가 설정되지 않았습니다.")
        sys.exit(1)

    # 1. 핵심 엔드포인트: APT 분양 상세
    print("\n\n" + "=" * 60)
    print("1단계: APT 분양 상세 (핵심 데이터)")
    print("=" * 60)
    apt_records = explore_endpoint("APT 분양 상세", "/getAPTLttotPblancDetail")

    # 2. APT 주택형별 (분양가 등)
    print("\n\n" + "=" * 60)
    print("2단계: APT 주택형별 (면적, 분양가)")
    print("=" * 60)
    if apt_records:
        # 첫 번째 APT의 관리번호로 주택형 조회
        house_manage_no = apt_records[0].get("HOUSE_MANAGE_NO")
        pblanc_no = apt_records[0].get("PBLANC_NO")
        if house_manage_no and pblanc_no:
            print(f"\n  → 관리번호: {house_manage_no}, 공고번호: {pblanc_no}")
            explore_endpoint(
                "APT 주택형별",
                "/getAPTLttotPblancMdl",
            )

    # 3. 나머지 엔드포인트 간략 탐색
    print("\n\n" + "=" * 60)
    print("3단계: 기타 엔드포인트 탐색")
    print("=" * 60)
    for name, path in ENDPOINTS.items():
        if "APT 분양" in name or "APT 주택" in name:
            continue
        explore_endpoint(name, path)

    print("\n\n" + "=" * 60)
    print("API 탐색 완료!")
    print("=" * 60)


if __name__ == "__main__":
    main()
