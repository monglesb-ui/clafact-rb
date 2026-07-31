"""전체 코퍼스(48,718문장) 오분류 의심 문장 프록시 스캔.

100건 예비 라벨링에서 발견한 D1~D6 결함(CLAFACT_실험_발견결함_목록.md)의 표면 패턴을
전체 문장에 정규식으로 재적용해, "이 유형의 오분류가 실제로 얼마나 되는가"를 사람
라벨링 없이 규모로 추정한다. 정답 라벨이 없으므로 이것은 확정된 오분류 집계가
아니라 "검토 후보(candidate) 목록"이다 — 사람 검토나 350건 골든셋 확장으로 확정해야 한다.

각 후보는 D1~D6 중 하나에 대응하는 "신규 규칙 후보"의 발동 여부이기도 하다:
지금 이 스크립트가 찾아낸 문장 = 그 신규 규칙을 도입했을 때 라벨이 바뀔 후보군.
"""
from __future__ import annotations

import csv
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IN_CSV = ROOT / "experiment" / "output" / "all_sentences_predictions.csv"
OUT_CSV = ROOT / "experiment" / "output" / "full_corpus_defect_candidates.csv"

# ── D1: 보류 후보 — mixed_claim 구조조건 대신 "의미적 모호성" 프록시 3종 ──
RE_D1_PRONOUN_REF = re.compile(r"(이|그|해당)\s*(회사들|기업들|이들|업체들|곳들)")
RE_D1_HEDGE = re.compile(r"사실상|(?:인|일)\s*셈이다|일\s*가능성이|사실상은")
RE_D1_CAUSAL = re.compile(r"영향을\s*끼쳤|신호다|신호[\"'”]|위기로\s*받아들|때문이다")
RE_ANY_QTY_HINT = re.compile(r"\d")  # 대략적 수치존재 판별용(정밀 판별은 parse.py 사용)

# ── D2: 동영상 플레이어 UI 노이즈 ──
RE_D2_VIDEO_UI = re.compile(
    r"Video Player is loading|Stream Type|Duration \d|Chapters descriptions|"
    r"Text Edge Style|Loaded\s*:|Semi-Transparent"
)

# ── D3: 인용문 내 부가정보 숫자 + 평가적 종결 ──
RE_QUOTE = re.compile(r"[\"“][^\"”]{5,}[\"”]")
RE_TREND_WORD = re.compile(r"급증|급감|증가|감소|상승|하락")
RE_D3_EVALUATIVE = re.compile(r"위기|신호|경고|심각")

# ── D4: 구어체 배수 표현(주관적 진술) ──
RE_D4_MULTIPLIER = re.compile(r"\d\s*[~∼]?\d*\s*배")
RE_D4_SUBJECTIVE = re.compile(r"아프|힘들|죽겠|괴롭")

# ── D5: 숫자 없는 최상급·최초성 표현(현재 RE_SUPERLATIVE가 놓치는 것) ──
RE_D5_FIRST_TIME = re.compile(r"처음|최초")
RE_D5_GAJANG = re.compile(r"가장")

# ── D6: "N주" 기간 표현(현재 UNITS/RE_DATE_TAIL에 없음) ──
RE_D6_WEEK = re.compile(r"\d+\s*주(?!일|년|말)")


def load_rows() -> list[dict]:
    with IN_CSV.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def scan(rows: list[dict]) -> tuple[list[dict], Counter]:
    candidates: list[dict] = []
    counts: Counter = Counter()

    for r in rows:
        s = r["sentence"]
        label = r["label"]
        reason = r["detect_reason"]

        # D1 — 현재 검증가능/검증불가로 확정됐지만 의미적 모호성 신호가 있는 것
        if label != "보류":
            hits = []
            if RE_D1_PRONOUN_REF.search(s) and RE_ANY_QTY_HINT.search(s):
                hits.append("D1a_지시대명사의존")
            if RE_D1_HEDGE.search(s):
                hits.append("D1b_해석적조건부표현")
            if RE_D1_CAUSAL.search(s) and RE_ANY_QTY_HINT.search(s):
                hits.append("D1c_수치인과혼합")
            for h in hits:
                counts[h] += 1
                candidates.append({"article_id": r["article_id"], "sentence": s,
                                    "current_label": label, "current_reason": reason,
                                    "candidate_defect": h})

        # D2 — 동영상 플레이어 노이즈가 검증가능/보류로 새어나간 경우
        if RE_D2_VIDEO_UI.search(s) and label != "검증불가":
            counts["D2_동영상UI노이즈"] += 1
            candidates.append({"article_id": r["article_id"], "sentence": s[:120] + "…",
                                "current_label": label, "current_reason": reason,
                                "candidate_defect": "D2_동영상UI노이즈"})

        # D3 — 인용문 내부에 추세어+평가적 종결어가 함께 있는데 검증가능으로 확정된 경우
        if (label == "검증가능" and reason == "numeric_plus_trend"
                and RE_QUOTE.search(s) and RE_TREND_WORD.search(s) and RE_D3_EVALUATIVE.search(s)):
            counts["D3_인용문평가성발언"] += 1
            candidates.append({"article_id": r["article_id"], "sentence": s,
                                "current_label": label, "current_reason": reason,
                                "candidate_defect": "D3_인용문평가성발언"})

        # D4 — 인용문 내부 배수 표현 + 주관적 감정/통증 어휘
        if (label == "검증가능" and RE_QUOTE.search(s)
                and RE_D4_MULTIPLIER.search(s) and RE_D4_SUBJECTIVE.search(s)):
            counts["D4_구어체배수표현"] += 1
            candidates.append({"article_id": r["article_id"], "sentence": s,
                                "current_label": label, "current_reason": reason,
                                "candidate_defect": "D4_구어체배수표현"})

        # D5 — 현재 검증불가(no_match)인데 "처음/최초" 또는 "가장"이 있는 경우
        if label == "검증불가" and reason == "no_match":
            if RE_D5_FIRST_TIME.search(s):
                counts["D5a_처음최초_미탐"] += 1
                candidates.append({"article_id": r["article_id"], "sentence": s,
                                    "current_label": label, "current_reason": reason,
                                    "candidate_defect": "D5a_처음최초_미탐"})
            elif RE_D5_GAJANG.search(s):
                counts["D5b_가장_미탐(정밀도위험)"] += 1
                candidates.append({"article_id": r["article_id"], "sentence": s,
                                    "current_label": label, "current_reason": reason,
                                    "candidate_defect": "D5b_가장_미탐(정밀도위험)"})

        # D6 — "N주" 표현이 있는데 현재 검증불가(no_match)로 빠진 경우
        if label == "검증불가" and reason == "no_match" and RE_D6_WEEK.search(s):
            counts["D6_주단위_미탐"] += 1
            candidates.append({"article_id": r["article_id"], "sentence": s,
                                "current_label": label, "current_reason": reason,
                                "candidate_defect": "D6_주단위_미탐"})

    return candidates, counts


def main() -> None:
    rows = load_rows()
    print(f"전체 문장 수: {len(rows)}")
    candidates, counts = scan(rows)

    with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["article_id", "sentence", "current_label",
                                           "current_reason", "candidate_defect"])
        w.writeheader()
        w.writerows(candidates)

    print(f"\n후보 문장 총 {len(candidates)}건 저장 → {OUT_CSV}")
    print("\n결함 유형별 후보 건수:")
    for k, v in sorted(counts.items()):
        pct = v / len(rows) * 100
        print(f"  {k}: {v}건 ({pct:.3f}% of 전체)")


if __name__ == "__main__":
    main()
