"""Gmail SMTP 이메일 발송"""
import logging
import smtplib
from datetime import date
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email import encoders
from pathlib import Path

logger = logging.getLogger(__name__)


class EmailSender:
    """Gmail SMTP 발송기"""

    def __init__(self, gmail_address: str, gmail_app_password: str, recipients: list[dict]):
        self.gmail_address = gmail_address
        self.gmail_app_password = gmail_app_password
        self.recipients = recipients

    def _build_subject(self, report: dict) -> str:
        today = date.today().isoformat()
        new = report.get("new_count", 0)
        closing = report.get("closing_count", 0)
        return f"[청약알리미] {today} 오늘의 분양 정보 (신규 {new}건, 마감임박 {closing}건)"

    def _wrap_html(self, report: dict) -> str:
        """AI 리포트 HTML을 이메일 템플릿으로 감싸기"""
        new = report.get("new_count", 0)
        active = report.get("active_count", 0)
        closing = report.get("closing_count", 0)
        today = date.today().strftime("%Y년 %m월 %d일")
        body_html = report.get("html", "")

        # AI 리포트 HTML 태그에 inline style 주입
        body_html = body_html.replace(
            "<h2>", '<h2 style="color:#0032e3; font-size:20px; font-weight:700; margin:28px 0 12px; padding-bottom:8px; border-bottom:2px solid #dee0ff;">'
        ).replace(
            "<h3>", '<h3 style="color:#2c3e50; font-size:16px; font-weight:600; margin:20px 0 8px;">'
        ).replace(
            "<strong>", '<strong style="color:#0032e3; font-weight:700;">'
        ).replace(
            "<p>", '<p style="margin:8px 0; font-size:15px; line-height:1.8;">'
        ).replace(
            "<ul>", '<ul style="padding-left:20px; margin:8px 0;">'
        ).replace(
            "<li>", '<li style="margin:4px 0;">'
        )

        # 이메일 클라이언트(네이버, Gmail 등)는 <style> 태그를 제거하므로 모든 스타일을 inline으로 적용
        return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>[청약알리미] {today}</title>
</head>
<body style="margin:0; padding:0; font-family:'Apple SD Gothic Neo','Malgun Gothic','맑은 고딕',-apple-system,sans-serif; background-color:#f4f4f4; color:#1a1c1c; line-height:1.7;">
<table width="100%" cellpadding="0" cellspacing="0" style="background-color:#f4f4f4;">
<tr><td align="center" style="padding:20px 0;">
<table width="680" cellpadding="0" cellspacing="0" style="max-width:680px; width:100%; background-color:#ffffff; border-radius:8px; overflow:hidden; box-shadow:0 2px 12px rgba(0,0,0,0.08);">

  <!-- Hero -->
  <tr>
    <td style="background:linear-gradient(135deg,#0032e3,#2f50ff); color:#ffffff; padding:44px 40px 36px;">
      <p style="margin:0 0 4px; font-size:11px; text-transform:uppercase; letter-spacing:2px; font-weight:700; color:rgba(255,255,255,0.7);">DAILY SUBSCRIPTION REPORT</p>
      <h1 style="margin:0 0 6px; font-size:28px; font-weight:800; letter-spacing:-0.5px; color:#ffffff;">🏠 오늘의 청약 알리미</h1>
      <p style="margin:0; font-size:14px; color:rgba(255,255,255,0.85);">{today}</p>
    </td>
  </tr>

  <!-- Badges -->
  <tr>
    <td style="padding:18px 40px; border-bottom:1px solid #eeeeee;">
      <span style="display:inline-block; padding:6px 18px; border-radius:20px; font-size:13px; font-weight:700; background-color:#2f50ff; color:#ffffff; margin-right:6px;">신규 {new}건</span>
      <span style="display:inline-block; padding:6px 18px; border-radius:20px; font-size:13px; font-weight:700; background-color:#feb300; color:#6a4800; margin-right:6px;">마감임박 {closing}건</span>
      <span style="display:inline-block; padding:6px 18px; border-radius:20px; font-size:13px; font-weight:700; background-color:#e8e8e8; color:#1a1c1c;">접수중 {active}건</span>
    </td>
  </tr>

  <!-- Content -->
  <tr>
    <td style="padding:32px 40px; font-size:15px; color:#1a1c1c; line-height:1.8;">
      {body_html}
    </td>
  </tr>

  <!-- CTA Button -->
  <tr>
    <td align="center" style="padding:8px 40px 32px;">
      <a href="https://www.applyhome.co.kr" style="display:inline-block; padding:14px 36px; background-color:#0032e3; color:#ffffff; font-size:15px; font-weight:700; text-decoration:none; border-radius:8px;">청약홈에서 상세 확인하기</a>
    </td>
  </tr>

  <!-- Footer -->
  <tr>
    <td style="background-color:#1a1c1c; color:#cccccc; padding:28px 40px; font-size:12px; line-height:1.8;">
      <p style="margin:0 0 6px; color:#ffffff; font-weight:700;">청약알리미 — 매일 아침 배달되는 청약 분석 리포트</p>
      <p style="margin:0 0 6px;">데이터 출처: 한국부동산원 청약홈 (<a href="https://www.applyhome.co.kr" style="color:#bbc3ff; text-decoration:underline;">applyhome.co.kr</a>)</p>
      <p style="margin:16px 0 0; color:#888888;">본 내용은 정보 제공 목적이며, 투자 권유가 아닙니다.<br>상세 내용은 청약홈 공고문을 반드시 확인하시기 바랍니다.</p>
    </td>
  </tr>

</table>
</td></tr>
</table>
</body>
</html>"""

    def _build_message(self, report: dict, excel_path: Path | None = None) -> MIMEMultipart:
        msg = MIMEMultipart("mixed")
        msg["Subject"] = self._build_subject(report)
        msg["From"] = self.gmail_address
        msg["To"] = ", ".join(r["address"] for r in self.recipients)

        # HTML 본문 (디자인 템플릿으로 감싸기)
        wrapped_html = self._wrap_html(report)
        html_part = MIMEText(wrapped_html, "html", "utf-8")
        msg.attach(html_part)

        # 엑셀 첨부 (한글 파일명 + xlsx MIME 타입 명시)
        if excel_path and Path(excel_path).exists():
            from email.header import Header

            with open(excel_path, "rb") as f:
                part = MIMEBase(
                    "application",
                    "vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
                part.set_payload(f.read())
            encoders.encode_base64(part)

            filename = Path(excel_path).name
            # RFC 2231 인코딩으로 한글 파일명 지원
            part.add_header(
                "Content-Disposition",
                "attachment",
                filename=("utf-8", "", filename),
            )
            part.add_header("Content-Type",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                name=("utf-8", "", filename),
            )
            msg.attach(part)

        return msg

    def send(self, report: dict, excel_path: Path | None = None) -> dict:
        if not self.recipients:
            return {"channel": "email", "status": "skipped", "recipient_count": 0, "error_message": None}

        try:
            msg = self._build_message(report, excel_path)
            addresses = [r["address"] for r in self.recipients]

            with smtplib.SMTP("smtp.gmail.com", 587) as smtp:
                smtp.starttls()
                smtp.login(self.gmail_address, self.gmail_app_password)
                smtp.sendmail(self.gmail_address, addresses, msg.as_string())

            logger.info(f"이메일 발송 성공: {len(addresses)}명")
            return {
                "channel": "email",
                "status": "success",
                "recipient_count": len(addresses),
                "error_message": None,
            }
        except Exception as e:
            logger.error(f"이메일 발송 실패: {e}")
            return {
                "channel": "email",
                "status": "failure",
                "recipient_count": 0,
                "error_message": str(e),
            }
