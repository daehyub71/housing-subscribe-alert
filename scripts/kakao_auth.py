"""카카오 OAuth 토큰 발급 스크립트

로컬에서 임시 웹서버를 띄워 인가 코드를 자동으로 받고,
Access Token + Refresh Token을 발급합니다.

사용법:
    python scripts/kakao_auth.py

사전 준비:
    1. 카카오 개발자 콘솔 → 앱 → 카카오 로그인 → 활성화 ON
    2. 카카오 개발자 콘솔 → 앱 → 카카오 로그인 → Redirect URI에 http://localhost:9999/callback 등록
       (또는 이 스크립트 실행 시 안내에 따라 등록)
"""
import json
import sys
import threading
import time
import webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

import requests

REST_API_KEY = "b94ed91bed3e86f236c749953892207a"
REDIRECT_URI = "http://localhost:9999/callback"

auth_code = None


class CallbackHandler(BaseHTTPRequestHandler):
    """인가 코드를 받는 임시 HTTP 핸들러"""

    def do_GET(self):
        global auth_code
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        if "code" in params:
            auth_code = params["code"][0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(
                "<html><body><h1>✅ 인가 코드 수신 완료!</h1>"
                "<p>이 창을 닫아도 됩니다.</p></body></html>".encode("utf-8")
            )
        else:
            error = params.get("error", ["unknown"])[0]
            error_desc = params.get("error_description", [""])[0]
            self.send_response(400)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(
                f"<html><body><h1>❌ 에러: {error}</h1>"
                f"<p>{error_desc}</p></body></html>".encode("utf-8")
            )

    def log_message(self, format, *args):
        pass  # 로그 억제


def get_token(code: str) -> dict:
    """인가 코드로 토큰 발급"""
    resp = requests.post(
        "https://kauth.kakao.com/oauth/token",
        data={
            "grant_type": "authorization_code",
            "client_id": REST_API_KEY,
            "redirect_uri": REDIRECT_URI,
            "code": code,
        },
    )
    return resp.json()


def main():
    print("=" * 60)
    print("카카오톡 OAuth 토큰 발급")
    print("=" * 60)
    print()
    print("⚠️  먼저 카카오 개발자 콘솔에서 Redirect URI를 등록하세요:")
    print()
    print(f"   {REDIRECT_URI}")
    print()
    print("   위치: 앱 > 제품 설정 > 카카오 로그인 > 일반 > Redirect URI")
    print()
    input("등록 완료 후 Enter를 눌러주세요...")

    # 1. 임시 웹서버 시작
    server = HTTPServer(("localhost", 9999), CallbackHandler)
    thread = threading.Thread(target=server.handle_request)
    thread.start()

    # 2. 브라우저에서 카카오 인증 페이지 열기
    auth_url = (
        f"https://kauth.kakao.com/oauth/authorize"
        f"?client_id={REST_API_KEY}"
        f"&redirect_uri={REDIRECT_URI}"
        f"&response_type=code"
        f"&scope=talk_message"
    )
    print(f"\n브라우저가 열립니다. 카카오 로그인 후 동의해주세요...")
    webbrowser.open(auth_url)

    # 3. 코드 수신 대기
    thread.join(timeout=120)
    server.server_close()

    if not auth_code:
        print("\n❌ 인가 코드를 받지 못했습니다. 다시 시도해주세요.")
        sys.exit(1)

    print(f"\n✅ 인가 코드 수신: {auth_code[:20]}...")

    # 4. 토큰 발급
    print("\n토큰 발급 중...")
    token_data = get_token(auth_code)

    if "access_token" in token_data:
        print(f"\n{'='*60}")
        print("✅ 토큰 발급 성공!")
        print(f"{'='*60}")
        print(f"  Access Token:  {token_data['access_token'][:30]}...")
        print(f"  Refresh Token: {token_data.get('refresh_token', 'N/A')[:30]}...")
        print(f"  만료: {token_data.get('expires_in', '?')}초")
        print()

        # .env 업데이트 안내
        print("아래 내용을 .env에 추가하세요:")
        print(f"  KAKAO_REST_API_KEY={REST_API_KEY}")
        print(f"  KAKAO_ACCESS_TOKEN={token_data['access_token']}")
        print(f"  KAKAO_REFRESH_TOKEN={token_data.get('refresh_token', '')}")

        # 토큰 파일 저장
        token_path = "kakao_token.json"
        with open(token_path, "w", encoding="utf-8") as f:
            json.dump(token_data, f, ensure_ascii=False, indent=2)
        print(f"\n토큰 파일 저장: {token_path}")

    else:
        print(f"\n❌ 토큰 발급 실패: {token_data}")
        sys.exit(1)


if __name__ == "__main__":
    main()
