"""Step 6/7/8 completion reports (DOCX, Korean) and handoff cards for manuscript A."""
import json, sys
from docx import Document
from docx.shared import Pt
OUT = sys.argv[1]
def rep(fn, title, sub, r1, r2, r3, r4, r5):
    d = Document(); st = d.styles["Normal"]; st.font.name = "Malgun Gothic"; st.font.size = Pt(10)
    d.add_heading(title, 0); d.add_paragraph(sub)
    d.add_heading("R-1 완료요약", 1); [d.add_paragraph(x) for x in r1]
    d.add_heading("R-2 핵심결과 (실측)", 1)
    t = d.add_table(rows=1, cols=2); t.style = "Light Grid Accent 1"; t.rows[0].cells[0].text, t.rows[0].cells[1].text = "항목", "값"
    for a, b in r2:
        c = t.add_row().cells; c[0].text, c[1].text = a, b
    d.add_heading("R-3 인계항목", 1); [d.add_paragraph(x, style="List Bullet") for x in r3]
    d.add_heading("R-4 미완성항목", 1); [d.add_paragraph(x, style="List Bullet") for x in r4]
    d.add_heading("R-5 다음단계안내", 1); [d.add_paragraph(x) for x in r5]
    d.save(f"{OUT}/{fn}")
rep("Step6_원고A_투고형식정비_완료보고서_20261130.docx", "Step 6 완료보고서: 원고 A (ES&T Letters) 투고 형식 정비", "작성일 2026-11-30",
    ["Letter 초안을 ES&T Letters(achemso, estlcu) 형식으로 정비하고 SI, 커버레터, TOC 그래픽, 코드 공개 패키지를 만들었습니다. 1차 평가 미흡 사항(제목 과장, −0.00 표기, SI 부재, 코드 공개, UAE 각주)을 모두 보완했습니다."],
    [("본문", "9쪽 PDF, 초록 165단어, 전체 약 2,340단어(상한 3,000), 그림 2"),
     ("제목", "Hourly particulate matter records in a global open air-quality archive are often 24-hour running means"),
     ("SI", "4쪽, 표 S1–S6, 판정 시계열 목록 CSV(516 시계열, 372곳)"),
     ("커버레터", "1쪽, 시의성 근거·관련 연구(camscast, AE in press) 명시"),
     ("TOC 그래픽", "3.25 × 1.75 in, 600 dpi"),
     ("코드 공개", "camscast 저장소 estl/ (56개 파일), v2.1.0 릴리스 예정, concept DOI 10.5281/zenodo.24440611"),
     ("수치 대조", "35구절, 누락 0")],
    ["manuscript/letter.tex·pdf, si.tex·pdf, cover_letter.tex·pdf, refs_estl.bib, SI_flagged_series.csv", "repo_update_estl_v2.1.0.zip (apply_estl.sh, 모의 저장소 시험 통과)"],
    ["[수행 필요] 박사님: 저장소 반영(apply_estl.sh) → push → v2.1.0 릴리스", "[확인 필요] 추천 심사자 4명 선정·이메일 확인", "[확인 필요] OpenAQ 사전 안내 여부", "[수집 불가] 튀르키예·칠레 기관 자료 대조 (SINCA 403, 튀르키예 포털 접속 불가)"],
    ["Step 7 인용 검증 후 Step 8 채점."])
rep("Step7_원고A_인용검증_완료보고서_20261130.docx", "Step 7 완료보고서: 원고 A 인용 검증 (GATE 7)", "작성일 2026-11-30 · 참고문헌 14건",
    ["참고문헌 14건을 4단계로 검증했습니다. DOI가 있는 8건은 Crossref 7·DataCite 1로 모두 실재와 서지 일치를 확인했고, Semantic Scholar에서 7건을 DOI로, Venter 2020은 제목으로 확인했습니다. DOI가 없는 6건(자료원·기관 문서·in press 논문)은 URL 응답 200을 확인했습니다. 허구 인용 0, 관련성 0.5 미만 0입니다."],
    [("DOI 문헌", "8건: Crossref 7 (제목 유사도 0.965–1.0, 제1저자·연도 일치), DataCite 1 (Zenodo)"),
     ("Semantic Scholar", "DOI 7건, 제목 1건(Venter 2020, PNAS DOI 미색인), Zenodo 미색인"),
     ("비DOI 6건", "OpenAQ 아카이브·ACT 자료·퀸즐랜드·Thai PBS·Open-Meteo URL 모두 HTTP 200; Kim et al. 2026 AE는 in press(억셉 2026-11-25)"),
     ("무결성 점수 / 허구", "1.0 / 0"),
     ("관련성", "0.6–1.0 (최저: Kim 2026 자기 인용 0.6)"),
     ("본인 논문", "2건 (Zenodo camscast, AE in press)")],
    ["results/step7_citation_layers.json", "refs_estl.bib (인용된 14건만 남김)"],
    ["[확인 필요] Venter 2020에는 2023년 정정문(PNAS)이 있습니다. 인용 목적(OpenAQ 이용 사례)과 무관하지만 심사 대비로 기록합니다.", "[확인 필요] Kim et al. 2026 DOI가 부여되면 갱신"],
    ["Step 8 채점(L1+L2+X2)."])
print("reports written")
