#!/usr/bin/env python3
"""
Gap 4 evaluation - ABSA accuracy on hand-labelled real review clauses.

Gold set: evaluation/absa_gold.csv - 106 (clause, aspect) pairs extracted
from the project's REAL collected reviews (data/hotel_reviews.csv, 82
reviews, 29 hotels) and labelled by hand for the sentiment expressed
toward that aspect in that clause (single annotator, the project author).
Distribution is skewed (95 Positive / 7 Neutral / 4 Negative) because the
collected reviews are mostly high-rated Google reviews - this is stated,
not hidden.

System under test: the lexicon ABSA (src/hotel_assistant/absa.py) scored
per clause exactly as analyze_review() does (lexicon_score -> 0-100 ->
label). The DeBERTa-v3 transformer component is evaluated separately
where its runtime is available; hotel-level transformer scores already
ship in data/hotel_aspect_transformer.csv.

Outputs: evaluation/results/absa_evaluation.csv + ABSA_EVALUATION.md
Usage: python evaluation/run_absa_evaluation.py
"""
import pathlib
import sys
from collections import Counter, defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd

from hotel_assistant import absa

CLASSES = ["Positive", "Neutral", "Negative"]


def prf(gold, pred, cls):
    tp = sum(1 for g, p in zip(gold, pred) if g == cls and p == cls)
    fp = sum(1 for g, p in zip(gold, pred) if g != cls and p == cls)
    fn = sum(1 for g, p in zip(gold, pred) if g == cls and p != cls)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return prec, rec, f1, tp + fn


def main():
    gold_df = pd.read_csv(ROOT / "evaluation" / "absa_gold.csv")
    preds = []
    for _, r in gold_df.iterrows():
        sc = absa.lexicon_score(str(r["clause"]))
        pts = (sc + 1) / 2 * 100
        preds.append(absa.label(pts))
    gold = list(gold_df["gold_label"])
    acc = sum(g == p for g, p in zip(gold, preds)) / len(gold)

    rows = []
    for cls in CLASSES:
        p, r_, f1, support = prf(gold, preds, cls)
        rows.append({"class": cls, "precision": round(p, 4),
                     "recall": round(r_, 4), "f1": round(f1, 4),
                     "support": support})
    per_aspect = {}
    for asp in sorted(gold_df["aspect"].unique()):
        idx = [i for i, a in enumerate(gold_df["aspect"]) if a == asp]
        per_aspect[asp] = (
            sum(gold[i] == preds[i] for i in idx) / len(idx), len(idx))
    out = pd.DataFrame(rows)
    out_path = ROOT / "evaluation" / "results" / "absa_evaluation.csv"
    out.to_csv(out_path, index=False)

    conf = Counter(zip(gold, preds))
    lines = ["# ABSA Evaluation (Gap 4) - lexicon ABSA vs hand labels", "",
             f"Gold set: **{len(gold)} (clause, aspect) pairs** from real "
             "collected reviews (data/hotel_reviews.csv), hand-labelled "
             "for this evaluation (single annotator).", "",
             f"Distribution: {dict(Counter(gold))} - skewed because the "
             "collected reviews are mostly high-rated; stated openly.", "",
             f"**Overall accuracy: {acc:.4f}**", "",
             "| class | precision | recall | f1 | support |",
             "|---|---|---|---|---|"]
    for _, r in out.iterrows():
        lines.append(f"| {r['class']} | {r['precision']} | {r['recall']} "
                     f"| {r['f1']} | {r['support']} |")
    lines += ["", "Per-aspect accuracy:", "",
              "| aspect | accuracy | n |", "|---|---|---|"]
    for asp, (a, n) in per_aspect.items():
        lines.append(f"| {asp} | {a:.4f} | {n} |")
    lines += ["", "Confusion (gold -> predicted):", ""]
    for (g, p), c in sorted(conf.items()):
        if g != p:
            lines.append(f"- {g} -> {p}: {c}")
    lines += ["",
              "Limits: single annotator; the Negative class has only 4 "
              "examples, so its metrics are indicative only. The blend "
              "used in production also includes the DeBERTa-v3 transformer "
              "scores (hotel level, data/hotel_aspect_transformer.csv).",
              ""]
    (ROOT / "evaluation" / "ABSA_EVALUATION.md").write_text(
        "\n".join(lines))
    print(out.to_string(index=False))
    print(f"accuracy: {acc:.4f} on {len(gold)} pairs")
    print(f"Saved: {out_path} and evaluation/ABSA_EVALUATION.md")


if __name__ == "__main__":
    main()
