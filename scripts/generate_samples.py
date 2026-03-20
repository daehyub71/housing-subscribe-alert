"""발송 샘플 파일 생성 — UI 디자인 참고용

실제 API 데이터를 수집하여 이메일/Slack/카카오 발송 형태의 샘플 파일을 저장합니다.
"""
import json
import sys
from datetime import date
from pathlib import Path

# 프로젝트 루트 추가
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.db.database import create_tables, get_session
from app.collectors.housing import HousingCollector
from app.services.excel import ExcelBuilder
from app.services.report import ReportGenerator, _format_announcement_list, _strip_html, _load_prompt
from app.channels.slack import SlackSender
from app.channels.kakao import KakaoSender
from app.db.models import HousingAnnouncement
from app.utils.config import load_env_config


def main():
    print("=" * 60)
    print("발송 샘플 파일 생성")
    print("=" * 60)

    config = load_env_config()

    # DB 준비 + 수집
    engine = create_tables()
    session = get_session(engine)

    existing = session.query(HousingAnnouncement).count()
    if existing == 0:
        print("\n[1/5] 데이터 수집 중...")
        collector = HousingCollector(
            service_key=config.data_go_kr_service_key,
            per_page=50,
        )
        result = collector.collect(session=session)
        print(f"  수집 완료: {result['total_collected']}건")
    else:
        print(f"\n[1/5] 기존 DB 데이터 사용 ({existing}건)")

    # 상태별 건수
    new_count = session.query(HousingAnnouncement).filter_by(status="신규").count()
    active_count = session.query(HousingAnnouncement).filter_by(status="접수중").count()
    closing_count = session.query(HousingAnnouncement).filter_by(status="마감임박").count()
    closed_count = session.query(HousingAnnouncement).filter_by(status="마감").count()
    print(f"  신규: {new_count}, 접수중: {active_count}, 마감임박: {closing_count}, 마감: {closed_count}")

    # 샘플 디렉토리
    sample_dir = Path("output/samples")
    sample_dir.mkdir(parents=True, exist_ok=True)

    # [2] 엑셀 샘플
    print("\n[2/5] 엑셀 샘플 생성...")
    excel_builder = ExcelBuilder(session=session)
    excel_path = excel_builder.build(output_dir=sample_dir)
    print(f"  저장: {excel_path}")

    # [3] AI 리포트 (mock)
    print("\n[3/5] AI 리포트 샘플 생성 (실제 GPT 호출)...")
    try:
        from openai import OpenAI
        client = OpenAI(api_key=config.openai_api_key)
        report_gen = ReportGenerator(session=session, openai_client=client)
        report = report_gen.generate()
    except Exception as e:
        print(f"  GPT 호출 실패, mock 리포트 사용: {e}")
        new_items = session.query(HousingAnnouncement).filter_by(status="신규").limit(5).all()
        closing_items = session.query(HousingAnnouncement).filter_by(status="마감임박").limit(5).all()

        report = {
            "html": (
                f"<h2>🏠 오늘의 청약 리포트 ({date.today().isoformat()})</h2>"
                f"<h3>📊 오늘의 요약</h3>"
                f"<p>오늘 <strong>신규 {new_count}건</strong>, 접수중 {active_count}건, "
                f"<strong>마감임박 {closing_count}건</strong>의 분양 공고가 있습니다.</p>"
                f"<h3>🆕 신규 공고 분석</h3>"
                + "".join(
                    f"<p><strong>{a.house_nm}</strong> ({a.subscrpt_area_nm}) — "
                    f"{a.tot_suply_hshldco or '?'}세대, "
                    f"접수: {a.rcept_bgnde} ~ {a.rcept_endde}, "
                    f"시공: {a.cnstrct_entrps_nm or '미정'}</p>"
                    for a in new_items
                )
                + f"<h3>⚠️ 마감 임박 긴급 안내</h3>"
                + "".join(
                    f"<p>🔴 <strong>{a.house_nm}</strong> ({a.subscrpt_area_nm}) — "
                    f"접수 마감: {a.rcept_endde}</p>"
                    for a in closing_items
                )
                + f"<h3>📍 지역별 비교</h3>"
                f"<p>이번 공고는 서울·경기·인천 수도권에 집중되어 있으며, "
                f"지방 광역시에서도 신규 공급이 이어지고 있습니다.</p>"
                f"<h3>💡 청약 전략 팁</h3>"
                f"<p>마감 임박 단지는 서둘러 청약 자격을 확인하시기 바랍니다. "
                f"특별공급 대상 여부(신혼, 다자녀, 생애최초)도 함께 체크하세요.</p>"
            ),
            "text": "",
            "new_count": new_count,
            "active_count": active_count,
            "closing_count": closing_count,
        }
        report["text"] = _strip_html(report["html"])

    # HTML 리포트 저장
    html_path = sample_dir / "sample_email_body.html"
    full_html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<style>
    body {{ font-family: 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif; max-width: 700px; margin: 0 auto; padding: 20px; color: #333; line-height: 1.7; }}
    h2 {{ color: #1a73e8; border-bottom: 3px solid #1a73e8; padding-bottom: 10px; }}
    h3 {{ color: #2c3e50; margin-top: 25px; }}
    strong {{ color: #e74c3c; }}
    p {{ margin: 8px 0; }}
    .footer {{ margin-top: 40px; padding-top: 20px; border-top: 1px solid #ddd; font-size: 12px; color: #999; }}
</style>
</head>
<body>
{report['html']}
<div class="footer">
    <p>이 뉴스레터는 <strong>청약알리미</strong>에서 자동 생성되었습니다.</p>
    <p>데이터 출처: 한국부동산원 청약홈 (applyhome.co.kr)</p>
    <p>본 내용은 정보 제공 목적이며, 투자 권유가 아닙니다.</p>
</div>
</body>
</html>"""
    html_path.write_text(full_html, encoding="utf-8")
    print(f"  이메일 HTML: {html_path}")

    # 텍스트 리포트 저장
    text_path = sample_dir / "sample_report_text.txt"
    text_path.write_text(report["text"], encoding="utf-8")
    print(f"  텍스트 리포트: {text_path}")

    # [4] Slack Block Kit 샘플
    print("\n[4/5] Slack 메시지 샘플 생성...")
    slack_sender = SlackSender(webhook_url="")
    blocks = slack_sender._build_blocks(report)
    slack_payload = {"blocks": blocks}
    slack_path = sample_dir / "sample_slack_message.json"
    slack_path.write_text(json.dumps(slack_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  Slack JSON: {slack_path}")

    # [5] 카카오톡 메시지 샘플
    print("\n[5/5] 카카오톡 메시지 샘플 생성...")
    kakao_sender = KakaoSender(access_token="")
    template = kakao_sender._build_template(report)
    kakao_path = sample_dir / "sample_kakao_message.json"
    kakao_path.write_text(json.dumps(template, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  카카오 JSON: {kakao_path}")

    # 메일 제목 샘플
    from app.channels.email import EmailSender
    email_sender = EmailSender("", "", [])
    subject = email_sender._build_subject(report)
    subject_path = sample_dir / "sample_email_subject.txt"
    subject_path.write_text(subject, encoding="utf-8")
    print(f"  메일 제목: {subject_path}")

    print(f"\n{'='*60}")
    print(f"샘플 파일 생성 완료!")
    print(f"디렉토리: {sample_dir.absolute()}")
    print(f"{'='*60}")

    session.close()


if __name__ == "__main__":
    main()
