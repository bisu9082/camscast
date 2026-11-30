"""Step 8 report (DOCX, Korean) and HO-6A/7A/8A handoff cards for manuscript A."""
import json, sys
from docx import Document
from docx.shared import Pt
OUT = sys.argv[1]
d = Document(); st = d.styles["Normal"]; st.font.name = "Malgun Gothic"; st.font.size = Pt(10)
d.add_heading("Step 8 완료보고서: 원고 A GATE 8 (PRM 채점)", 0)
d.add_paragraph("작성일 2026-11-30 · 타깃 Environmental Science & Technology Letters (Letter)")
d.add_heading("R-1 완료요약", 1)
d.add_paragraph("미흡 사항을 보완한 최종본을 전문가별로 개별 채점하고, 토의를 거쳐 합의했습니다. 판정권은 L1(ESTL 편집장), L2(ESTL 부편집장), X2(측정망·아카이브)가 가집니다. 합계는 +3으로 ACCEPT이며, 투고 진행으로 판정했습니다. 토의에서 합의한 그림 1a 마커 확대는 반영을 마쳤습니다.")
d.add_heading("R-2 핵심결과 (실측)", 1)
d.add_paragraph("1라운드: 개별 판단 (N 새로움 · R 엄밀성 · E 근거 · C 명료성)")
t = d.add_table(rows=1, cols=7); t.style = "Light Grid Accent 1"
for c, h in zip(t.rows[0].cells, ["ID", "N", "R", "E", "C", "점수", "판단 요지"]): c.text = h
rows = [("L1 ESTL 편집장", "+1", "+1", "+1", "+1", "+1", "공개 아카이브 전체를 대상으로 한 첫 정량이며 정답 대조까지 갖춤. 범위 적합(ESTL 노출 편향 Letter 선례 doi:10.1021/acs.estlett.5c01282). 제목 과장 해소"),
        ("L2 ESTL 부편집장", "+1", "+1", "+1", "0", "+1", "검증 5겹, 모든 결과가 SI 표로 추적됨. 그림 1a 점 가독성 지적 → 마커 확대 반영"),
        ("X2 측정망·아카이브", "+1", "+1", "0", "+1", "+1", "권고 구체적. 튀르키예·칠레 기관 근거는 [수집 불가]이나 사유를 공개했고 핵심 주장은 ACT·태국으로 성립"),
        ("X1 CAMS (보조)", "", "", "", "", "+1", "예보와 재분석 차이를 한계에 밝힘. 호주 결과가 약한 이유 설명됨"),
        ("X3 통계 (보조)", "", "", "", "", "+1", "폐기한 규칙, seed별 결과, 양성 대조 누락 원인 공개. 재현 가능"),
        ("X4 중동 (보조)", "", "", "", "", "+1", "UAE 각주 반영"),
        ("R1 ER (교차)", "", "", "", "", "—", "원고 B와 중복 없음, 커버레터 서술 정확"),
        ("R2 ER (교차)", "", "", "", "", "—", "노출 영향은 '검증 안 함'으로 둠. 과장 없음")]
for r in rows:
    cs = t.add_row().cells
    for c, v in zip(cs, r): c.text = v
d.add_paragraph("")
t2 = d.add_table(rows=1, cols=2); t2.style = "Light Grid Accent 1"
t2.rows[0].cells[0].text, t2.rows[0].cells[1].text = "항목", "값"
for a, b in [("PRM 합계 (L1+L2+X2)", "+3 → ACCEPT (투고 진행)"), ("편집장 거부권", "해당 없음 (새로움·범위 모두 +1)"),
             ("품질 4기준 평가", "N·R·E·C 전원 평가 완료"), ("수치 대조", "35구절, 누락 0 (그림 재작성 후 재확인)"),
             ("인용 무결성 (Step 7)", "1.0, 허구 0, 관련성 최저 0.6"),
             ("그림 1a 수정", "판정 위치 마커 s 3.5 → 9, 흰 테두리 추가; 371곳 표시")]:
    c = t2.add_row().cells; c[0].text, c[1].text = a, b
d.add_heading("2라운드: 토의와 합의", 1)
for x in ["L2 → L1: 추천 심사자 4명은 필수. 실존 인물이므로 후보만 제시하고 저자가 선정. OpenAQ 관계자는 이해관계로 제외.",
          "L1: 동의. OpenAQ에는 사전 안내만, 발송 여부는 저자 결정.",
          "X2 → L2: 마커 확대 동의, 투고 묶음 전 반영 → 반영 완료.",
          "X3: v2.1.0 릴리스 전에는 원고의 'release v2.1.0' 표기가 사실이 아님. 투고 전 릴리스 완료 확인 필수.",
          "합의: ACCEPT, 투고 진행. 소수 의견(X2): 제목에 OpenAQ를 넣는 편이 독자에게 정직함 — 기록으로 남김."]:
    d.add_paragraph(x, style="List Bullet")
d.add_heading("R-3 인계항목", 1)
for x in ["letter.pdf (9쪽), si.pdf (4쪽), cover_letter.pdf, SI_flagged_series.csv, Fig1·Fig2·TOC (PNG/PDF)",
          "repo_update_estl_v2.1.0.zip (apply_estl.sh)", "추천 심사자 후보 5명 (인용 문헌 저자, 서지는 Crossref로 확인)", "OpenAQ 사전 안내문 초안"]:
    d.add_paragraph(x, style="List Bullet")
d.add_heading("R-4 미완성항목", 1)
for x in ["[수행 필요] 저자: 저장소 반영 → push → v2.1.0 릴리스 → Zenodo 버전 생성 확인", "[확인 필요] 추천 심사자 4명 선정, 소속·이메일 확인",
          "[확인 필요] OpenAQ 사전 안내 발송 여부", "[수집 불가] 튀르키예·칠레 기관 자료 대조", "[수행 필요] ES&T Letters 투고 (저자 직접)"]:
    d.add_paragraph(x, style="List Bullet")
d.add_heading("R-5 다음단계안내", 1)
d.add_paragraph("릴리스 확인 후 ACS Paragon Plus에서 투고합니다. 원고 A 투고 후 원고 B(Environmental Research, camscast 기제 확장)를 시작합니다.")
d.save(f"{OUT}/Step8_원고A_GATE8_PRM채점_완료보고서_20261130.docx")

cards = {
 "HO-6A": {"handoff_id": "HO-6A", "from_step": 6, "to_step": 7, "completed_at": "2026-11-30", "gate_passed": True,
           "visual_outputs": ["figures/Fig1_map_shares.png", "figures/Fig2_groundtruth_impact.png", "figures/TOC_graphic.png"],
           "cover_letter": "manuscript/cover_letter.pdf", "references_bib": "manuscript/refs_estl.bib (14건)",
           "si": "manuscript/si.pdf (4쪽, S1–S6) + SI_flagged_series.csv (516 시계열, 372곳)",
           "code_package": "repo_update_estl_v2.1.0.zip (estl/ 56개 파일)", "unresolved": ["v2.1.0 릴리스 (저자 실행)"]},
 "HO-7A": {"handoff_id": "HO-7A", "from_step": 7, "to_step": 8, "completed_at": "2026-11-30", "gate_passed": True,
           "gate_checklist": {"refs_total": 14, "doi_verified": 8, "crossref": 7, "datacite": 1, "url_200": 6, "hallucinated": 0,
                              "integrity_score": 1.0, "min_relevance": 0.6, "removed_low_relevance": 0},
           "citation_verification": "results/step7_citation_layers.json", "paper_final": "manuscript/letter.pdf",
           "unresolved": ["Venter 2020 정정문(2023) 기록", "Kim 2026 AE DOI 부여 시 갱신"]},
 "HO-8A": {"handoff_id": "HO-8A", "from_step": 8, "to_step": "submission", "completed_at": "2026-11-30", "gate_passed": True,
           "prm": {"L1": 1, "L2": 1, "X2": 1, "sum": 3, "decision": "ACCEPT", "editor_veto": False},
           "quality_criteria": {"L1": {"N": 1, "R": 1, "E": 1, "C": 1}, "L2": {"N": 1, "R": 1, "E": 1, "C": 0}, "X2": {"N": 1, "R": 1, "E": 0, "C": 1}},
           "auxiliary": {"X1": 1, "X3": 1, "X4": 1, "R1": "중복 없음", "R2": "과장 없음"},
           "fixes_after_discussion": ["Fig 1a 마커 확대 (반영 완료)"],
           "minority_opinion": "X2: 제목에 OpenAQ 명시 선호",
           "target_journal": "Environmental Science & Technology Letters (Letter)",
           "unresolved": ["저장소 v2.1.0 릴리스", "추천 심사자 4명 선정", "OpenAQ 사전 안내 여부", "튀르키예·칠레 [수집 불가]", "투고는 저자 직접"],
           "docx_report": "Step8_원고A_GATE8_PRM채점_완료보고서_20261130.docx"}}
with open(f"{OUT}/HO-6A_7A_8A_원고A_20261130.txt", "w", encoding="utf-8") as f:
    for k, v in cards.items():
        f.write(f"=== HANDOFF CARD [{k}] ===\n{json.dumps(v, ensure_ascii=False, indent=2)}\n=== END {k} ===\n\n")
print("step8 written")
