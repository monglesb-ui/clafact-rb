"""Phase 1~4 실행 스크립트 — 규칙 기반(A1) 수치 검증가능성 분류 실험.

이 스크립트는 다음을 한 번에 수행한다 (기획 문서 3.1~3.3 대응):
  1) CSV 전체 로드 + 본문 정제(strip_site_chrome) + 문장 분리
  2) 앵커 검출률 등 입력 품질 기초 통계 산출
  3) 전체 문장에 규칙 기반 A1 판별(detect.is_candidate 계열) 적용
  4) 라벨링용 표본(층화추출) 추출 + 규칙 판정 결과를 CSV로 저장

LLM(`detect_llm.py`)·임베딩(`retrieve_semantic.py`)은 의도적으로 사용하지 않는다 —
이 실험은 "규칙 기술만"의 성능을 재는 것이 목적이다.
"""
from __future__ import annotations

import csv
import json
import random
import sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from clafact.pipeline import ingest, detect  # noqa: E402

CSV_PATH = ROOT / "news_data" / "[AI 기반 뉴스 사실검증 시스템] 프로젝트 데이터.csv"
OUT_DIR = ROOT / "experiment" / "output"
OUT_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_SEED = 20250731


def classify_sentence(sentence: str) -> dict:
    """detect.is_candidate() 의 내부 분기를 그대로 재현하되, '어느 분기가 발동했는지'와
    '보류(mixed_claim)' 상태까지 함께 남긴다. 규칙 코드 자체는 수정하지 않고 같은
    함수들(has_extractable_unit_quantity 등)을 재사용해 정의 단일 출처를 유지한다.
    """
    s = sentence.strip()
    if not s:
        return dict(label="검증불가", detect_reason="empty", exclusion_reason="", which_rule="")

    excl = detect.exclusion_reason(s)
    if not s or detect.RE_NOISE_ONLY.match(s) or excl:
        return dict(label="검증불가", detect_reason="noise_or_excluded",
                     exclusion_reason=excl or "RE_NOISE_ONLY", which_rule="")

    from clafact.pipeline.parse import has_extractable_unit_quantity, has_numeric_expression

    reason = None
    if has_extractable_unit_quantity(s):
        reason = "unit_quantity"
    elif has_numeric_expression(s) and detect.RE_TREND.search(s):
        reason = "numeric_plus_trend"
    elif detect.RE_SUPERLATIVE.search(s):
        reason = "superlative_no_number"
    else:
        rid = detect.which_rule(s)
        if rid:
            reason = f"rule_card:{rid}"

    if reason is None:
        return dict(label="검증불가", detect_reason="no_match", exclusion_reason="", which_rule="")

    mixed = detect.mixed_claim_reason(s)
    label = "보류" if mixed else "검증가능"
    return dict(label=label, detect_reason=reason, exclusion_reason="",
                which_rule=detect.which_rule(s) or "", mixed_claim_reason=mixed or "")


def main() -> None:
    print(f"[1] CSV 로딩: {CSV_PATH.name}")
    raw_rows = list(csv.DictReader(CSV_PATH.open(encoding="utf-8-sig", newline="")))
    total_rows = len(raw_rows)

    # load_articles()는 anchored 플래그를 버리므로, 입력 품질 통계용으로 별도 집계한다
    anchored_count = 0
    body_empty_count = 0
    for row in raw_rows:
        raw_body = ingest._pick(row, "body")
        _, anchored = ingest.strip_site_chrome(raw_body)
        if anchored:
            anchored_count += 1
        if not raw_body.strip():
            body_empty_count += 1

    articles = ingest.load_articles(CSV_PATH)
    n_articles = len(articles)
    n_sentences = sum(len(a.sentences) for a in articles)
    label_counts = Counter(a.label for a in articles)

    print(f"    원본 행 수: {total_rows}")
    print(f"    로드된 기사 수(중복/본문없음 제외 후): {n_articles}")
    print(f"    앵커(입력 타임스탬프) 검출률: {anchored_count}/{total_rows} "
          f"({anchored_count/total_rows:.1%})")
    print(f"    검색 구분 레이블 분포: {dict(label_counts)}")
    print(f"    총 문장 수: {n_sentences}")

    print("[2] 전체 문장에 규칙 기반 A1 판별 적용 중...")
    all_rows: list[dict] = []
    for art in articles:
        for idx, sent in enumerate(art.sentences):
            result = classify_sentence(sent)
            all_rows.append({
                "article_id": art.article_id,
                "article_label": art.label,
                "sentence_idx": idx,
                "sentence": sent,
                **result,
            })

    label_dist = Counter(r["label"] for r in all_rows)
    reason_dist = Counter(r["detect_reason"] for r in all_rows if r["label"] != "검증불가")
    excl_dist = Counter(r["exclusion_reason"] for r in all_rows if r["exclusion_reason"])

    print(f"    예측 라벨 분포: {dict(label_dist)}")
    print(f"    (검증가능/보류) 탐지 근거 분포: {dict(reason_dist)}")
    print(f"    제외 사유 분포: {dict(excl_dist)}")

    full_out = OUT_DIR / "all_sentences_predictions.csv"
    with full_out.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=[
            "article_id", "article_label", "sentence_idx", "sentence",
            "label", "detect_reason", "exclusion_reason", "which_rule", "mixed_claim_reason",
        ])
        w.writeheader()
        for r in all_rows:
            w.writerow({k: r.get(k, "") for k in w.fieldnames})
    print(f"[3] 전체 예측 결과 저장: {full_out} ({len(all_rows)}행)")

    # ── 예비 라벨링용 소규모 표본(50~100건) 추출: 층화추출 ──
    # True(경제기사) 기사에서 다수, False(비경제) 기사에서 반례 소수.
    # "예측=검증가능" 문장만 대상으로 하면 반례 검증이 안 되므로, 라벨과 무관하게
    # 문장 자체를 기사군 비율대로 뽑는다(규칙이 놓친 FN도 표본에 들어와야 함).
    rng = random.Random(RANDOM_SEED)
    by_article_label: dict[str, list[dict]] = {"True": [], "False": []}
    for r in all_rows:
        by_article_label.setdefault(r["article_label"], []).append(r)

    n_true_sample = 70
    n_false_sample = 30
    true_pool = by_article_label.get("True", [])
    false_pool = by_article_label.get("False", [])
    sample = (
        rng.sample(true_pool, min(n_true_sample, len(true_pool)))
        + rng.sample(false_pool, min(n_false_sample, len(false_pool)))
    )
    rng.shuffle(sample)

    sample_out = OUT_DIR / "pilot_labeling_sample.csv"
    with sample_out.open("w", encoding="utf-8-sig", newline="") as f:
        fieldnames = ["article_id", "article_label", "sentence_idx", "sentence",
                      "label", "detect_reason", "exclusion_reason", "which_rule",
                      "mixed_claim_reason", "gold_label", "gold_note"]
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in sample:
            row = {k: r.get(k, "") for k in fieldnames}
            row["gold_label"] = ""   # 사람이 채울 정답 칸: 검증가능 / 검증불가 / 보류
            row["gold_note"] = ""    # 사람이 채울 근거/코멘트
            w.writerow(row)
    print(f"[4] 예비 라벨링 표본 저장: {sample_out} ({len(sample)}행 = True {min(n_true_sample,len(true_pool))} + False {min(n_false_sample,len(false_pool))})")

    stats = {
        "total_csv_rows": total_rows,
        "loaded_articles": n_articles,
        "anchor_detected": anchored_count,
        "anchor_detection_rate": round(anchored_count / total_rows, 4),
        "body_empty_rows": body_empty_count,
        "article_label_distribution": dict(label_counts),
        "total_sentences": n_sentences,
        "predicted_label_distribution": dict(label_dist),
        "detect_reason_distribution": dict(reason_dist),
        "exclusion_reason_distribution": dict(excl_dist),
        "rule_cards_loaded": len(detect.rule_patterns()),
        "pilot_sample_size": len(sample),
    }
    stats_out = OUT_DIR / "phase1_stats.json"
    stats_out.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[5] 통계 요약 저장: {stats_out}")


if __name__ == "__main__":
    main()
