"""Phase 5 — 예비 라벨링(100건) 기반 평가지표 계산 + 오류분석.

입력: experiment/output/pilot_labeling_sample_gold_completed.csv (gold_label 채워짐)
출력:
  - experiment/output/phase5_eval_report.json  (지표 전체)
  - experiment/output/phase5_eval_report.md    (사람이 읽는 보고서)
"""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IN_CSV = ROOT / "experiment" / "output" / "pilot_labeling_sample_gold_completed.csv"
OUT_JSON = ROOT / "experiment" / "output" / "phase5_eval_report.json"
OUT_MD = ROOT / "experiment" / "output" / "phase5_eval_report.md"

LABELS = ["검증가능", "검증불가", "보류"]


def load_rows() -> list[dict]:
    with IN_CSV.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["gold_label"] = r["gold_label"].strip()
        r["label"] = r["label"].strip()  # predicted
        if r["gold_label"] not in LABELS:
            raise ValueError(f"알 수 없는 gold_label: {r['gold_label']!r} (article {r['article_id']})")
    return rows


def confusion_matrix(rows: list[dict]) -> dict[str, dict[str, int]]:
    cm = {g: {p: 0 for p in LABELS} for g in LABELS}
    for r in rows:
        cm[r["gold_label"]][r["label"]] += 1
    return cm


def prf_per_class(cm: dict[str, dict[str, int]]) -> dict[str, dict[str, float]]:
    out = {}
    for c in LABELS:
        tp = cm[c][c]
        fn = sum(cm[c][p] for p in LABELS if p != c)          # gold=c, pred!=c
        fp = sum(cm[g][c] for g in LABELS if g != c)          # gold!=c, pred=c
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
        out[c] = {"tp": tp, "fp": fp, "fn": fn, "precision": round(precision, 4),
                  "recall": round(recall, 4), "f1": round(f1, 4)}
    return out


def main() -> None:
    rows = load_rows()
    n = len(rows)
    gold_dist = Counter(r["gold_label"] for r in rows)
    pred_dist = Counter(r["label"] for r in rows)

    cm = confusion_matrix(rows)
    prf = prf_per_class(cm)
    accuracy = sum(cm[c][c] for c in LABELS) / n
    macro_f1 = sum(v["f1"] for v in prf.values()) / len(LABELS)
    macro_precision = sum(v["precision"] for v in prf.values()) / len(LABELS)
    macro_recall = sum(v["recall"] for v in prf.values()) / len(LABELS)

    # 이진 축약: 보류를 "검증가능"쪽에 합쳐(둘 다 "완전 자동 기각은 아님") 재계산
    # — 실무적으로 "검증불가로 확실히 걸러낸 것" vs "그 외(후속 처리 필요)"가 더 중요한 지표이기 때문
    def collapse(label: str) -> str:
        return "검증불가" if label == "검증불가" else "검증대상(가능+보류)"

    cm2 = {"검증대상(가능+보류)": {"검증대상(가능+보류)": 0, "검증불가": 0},
           "검증불가": {"검증대상(가능+보류)": 0, "검증불가": 0}}
    for r in rows:
        cm2[collapse(r["gold_label"])][collapse(r["label"])] += 1
    tp2 = cm2["검증대상(가능+보류)"]["검증대상(가능+보류)"]
    fn2 = cm2["검증대상(가능+보류)"]["검증불가"]
    fp2 = cm2["검증불가"]["검증대상(가능+보류)"]
    tn2 = cm2["검증불가"]["검증불가"]
    recall2 = tp2 / (tp2 + fn2) if (tp2 + fn2) else 0.0
    precision2 = tp2 / (tp2 + fp2) if (tp2 + fp2) else 0.0
    f1_2 = (2 * precision2 * recall2 / (precision2 + recall2)) if (precision2 + recall2) else 0.0

    # False(비경제/사건사고) 기사 그룹 오탐률: gold_label이 검증불가인데 예측이 검증가능인 비율
    false_group = [r for r in rows if r["article_label"] == "False"]
    false_group_gold_neg = [r for r in false_group if r["gold_label"] == "검증불가"]
    false_group_fp = [r for r in false_group_gold_neg if r["label"] == "검증가능"]
    false_fp_rate = len(false_group_fp) / len(false_group_gold_neg) if false_group_gold_neg else None

    # FN / FP 대표 사례 (규칙이 놓쳤거나 과잉포집한 문장)
    fn_cases = [r for r in rows if r["gold_label"] == "검증가능" and r["label"] != "검증가능"]
    fp_cases = [r for r in rows if r["gold_label"] != "검증가능" and r["label"] == "검증가능"]
    hold_confusions = [r for r in rows if r["gold_label"] == "보류" or r["label"] == "보류"]

    # ── 정의 범위(scope) 분리: 규칙은 "수치 검증가능성"만 다루도록 설계됐다.
    # gold_label=검증가능 인데 문장에 숫자가 아예 없는 경우는 "규칙이 놓친 것"이 아니라
    # 라벨러가 더 넓은 의미의 "일반 사실검증가능성"으로 판단한 것 — 정의 범위 밖.
    import re as _re
    HAS_DIGIT = _re.compile(r"\d")
    fn_no_digit = [r for r in fn_cases if not HAS_DIGIT.search(r["sentence"])]
    fn_with_digit = [r for r in fn_cases if HAS_DIGIT.search(r["sentence"])]

    # 범위 내(scope-in) 재계산: gold=검증가능 중 숫자 있는 것만 "진짜 양성"으로 취급
    scope_in_rows = [r for r in rows if r["gold_label"] != "검증가능" or HAS_DIGIT.search(r["sentence"])]
    cm_scope = {g: {p: 0 for p in LABELS} for g in LABELS}
    for r in scope_in_rows:
        cm_scope[r["gold_label"]][r["label"]] += 1
    prf_scope = prf_per_class(cm_scope)
    n_scope = len(scope_in_rows)
    accuracy_scope = sum(cm_scope[c][c] for c in LABELS) / n_scope if n_scope else 0.0
    macro_f1_scope = sum(v["f1"] for v in prf_scope.values()) / len(LABELS)

    report = {
        "n_samples": n,
        "gold_distribution": dict(gold_dist),
        "predicted_distribution": dict(pred_dist),
        "confusion_matrix_gold_rows_pred_cols": cm,
        "per_class_prf": prf,
        "accuracy": round(accuracy, 4),
        "macro_precision": round(macro_precision, 4),
        "macro_recall": round(macro_recall, 4),
        "macro_f1": round(macro_f1, 4),
        "binary_collapsed_검증대상_vs_검증불가": {
            "confusion_matrix": cm2,
            "precision": round(precision2, 4),
            "recall": round(recall2, 4),
            "f1": round(f1_2, 4),
        },
        "false_article_group_false_positive_rate": (
            round(false_fp_rate, 4) if false_fp_rate is not None else None
        ),
        "false_article_group_n": len(false_group),
        "false_article_group_gold_negative_n": len(false_group_gold_neg),
        "false_article_group_fp_n": len(false_group_fp),
        "n_false_negatives": len(fn_cases),
        "n_false_positives": len(fp_cases),
        "n_hold_involved": len(hold_confusions),
        "scope_analysis": {
            "note": "gold=검증가능 인데 문장에 숫자가 전혀 없는 FN은 '정의범위 밖'(일반 사실검증 vs 수치검증)으로 분리",
            "fn_no_digit_scope_mismatch": len(fn_no_digit),
            "fn_with_digit_real_miss_candidate": len(fn_with_digit),
            "scope_in_n_samples": n_scope,
            "scope_in_confusion_matrix": cm_scope,
            "scope_in_per_class_prf": prf_scope,
            "scope_in_accuracy": round(accuracy_scope, 4),
            "scope_in_macro_f1": round(macro_f1_scope, 4),
        },
    }
    OUT_JSON.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    # ── 마크다운 보고서 ──
    md = []
    md.append("# Phase 5 평가 리포트 (예비 라벨링 100건 기준)\n")
    md.append(f"- 표본 수: {n} (True기사 70 + False기사 30)")
    md.append(f"- gold 라벨 분포: {dict(gold_dist)}")
    md.append(f"- 예측 라벨 분포: {dict(pred_dist)}\n")

    md.append("## 혼동행렬 (행=정답, 열=예측)\n")
    md.append("| gold\\pred | " + " | ".join(LABELS) + " |")
    md.append("|---|" + "---|" * len(LABELS))
    for g in LABELS:
        md.append(f"| {g} | " + " | ".join(str(cm[g][p]) for p in LABELS) + " |")

    md.append("\n## 클래스별 Precision/Recall/F1\n")
    md.append("| 클래스 | TP | FP | FN | Precision | Recall | F1 |")
    md.append("|---|---|---|---|---|---|---|")
    for c in LABELS:
        v = prf[c]
        md.append(f"| {c} | {v['tp']} | {v['fp']} | {v['fn']} | {v['precision']} | {v['recall']} | {v['f1']} |")

    md.append(f"\n**정확도(Accuracy)**: {report['accuracy']}")
    md.append(f"**Macro Precision/Recall/F1**: {report['macro_precision']} / {report['macro_recall']} / {report['macro_f1']}\n")

    md.append("## 이진 축약 지표 (검증불가 vs 검증대상[가능+보류])\n")
    md.append(f"- Precision {precision2:.4f} / Recall {recall2:.4f} / F1 {f1_2:.4f}")
    md.append(f"- 혼동행렬: {cm2}\n")

    md.append("## False(비경제·사건사고) 기사 그룹 오탐률\n")
    md.append(f"- False 그룹 표본: {len(false_group)}건, 이 중 gold=검증불가: {len(false_group_gold_neg)}건")
    md.append(f"- 오탐(gold=검증불가인데 예측=검증가능): {len(false_group_fp)}건")
    md.append(f"- **오탐률: {false_fp_rate:.4f}**" if false_fp_rate is not None else "- 오탐률: 계산 불가(분모 0)")

    md.append("\n## 정의 범위(scope) 분리 재분석\n")
    md.append(f"- FN {len(fn_cases)}건 중 문장에 숫자가 전혀 없는 경우: **{len(fn_no_digit)}건** "
               "→ 규칙의 설계 범위(수치 검증가능성)를 벗어난 것이지, 규칙의 결함이 아님")
    md.append(f"- FN {len(fn_cases)}건 중 숫자가 있는데 놓친 경우: **{len(fn_with_digit)}건** → 진짜 규칙 개선 대상")
    md.append(f"- 범위 내(scope-in) 재계산 표본 수: {n_scope}")
    md.append(f"- 범위 내 Accuracy: {accuracy_scope:.4f} / 범위 내 Macro F1: {macro_f1_scope:.4f}\n")
    md.append("| 클래스 | Precision | Recall | F1 |")
    md.append("|---|---|---|---|")
    for c in LABELS:
        v = prf_scope[c]
        md.append(f"| {c} | {v['precision']} | {v['recall']} | {v['f1']} |")

    md.append("\n## False Negative 사례 (규칙이 놓친 검증가능 문장)\n")
    for r in fn_cases:
        md.append(f"- `[{r['article_id']}]` {r['sentence']}")
        md.append(f"  - 예측: {r['label']}({r['detect_reason']}) / gold_note: {r['gold_note']}")

    md.append("\n## False Positive 사례 (규칙이 과잉 포집한 문장)\n")
    for r in fp_cases:
        md.append(f"- `[{r['article_id']}]` {r['sentence']}")
        md.append(f"  - 예측근거: {r['detect_reason']} / gold: {r['gold_label']} / gold_note: {r['gold_note']}")

    OUT_MD.write_text("\n".join(md), encoding="utf-8")
    print(f"JSON 저장: {OUT_JSON}")
    print(f"MD 저장: {OUT_MD}")
    print(f"Accuracy={report['accuracy']}, Macro F1={report['macro_f1']}, "
          f"False그룹 오탐률={report['false_article_group_false_positive_rate']}")


if __name__ == "__main__":
    main()
