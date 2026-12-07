#!/usr/bin/env python3
"""
Gap 8a - Sentiment classification evaluation (BERT + lexicon baseline).

Labelled set: the project's REAL collected reviews (data/hotel_reviews.csv)
whose text embeds the reviewer's own Google rating, e.g. "[Name, 5/5,
Google]". 35 of 82 reviews carry such a rating. Label rule (matching the
BERT training rule Reviewer_Score >= 7/10 = Positive): embedded rating
>= 3.5/5 -> Positive, else Negative. The set is small and skewed
(31 Positive / 4 Negative) - stated openly; treat as a cross-domain
sanity check, not a replacement for the 515K test split (87.37%).

Systems:
  - Lexicon baseline (absa.lexicon_score over the whole review).
  - Trained BERT (models/bert-hotel-515k-final) when torch + transformers
    are installed; otherwise this part is reported as not run.

Outputs: evaluation/results/sentiment_evaluation.csv + SENTIMENT_EVALUATION.md
Usage: python evaluation/run_sentiment_evaluation.py
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd

from hotel_assistant import absa

PAT = re.compile(r"\[\s*[^,\]]+,\s*(\d(?:\.\d+)?)\s*/\s*5\s*,")


def prf(gold, pred, cls):
    tp = sum(1 for g, p in zip(gold, pred) if g == cls and p == cls)
    fp = sum(1 for g, p in zip(gold, pred) if g != cls and p == cls)
    fn = sum(1 for g, p in zip(gold, pred) if g == cls and p != cls)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return prec, rec, f1


def report(name, gold, pred, rows, confs):
    acc = sum(g == p for g, p in zip(gold, pred)) / len(gold)
    for cls in ("Positive", "Negative"):
        p, r_, f1 = prf(gold, pred, cls)
        rows.append({"system": name, "class": cls,
                     "precision": round(p, 4), "recall": round(r_, 4),
                     "f1": round(f1, 4),
                     "support": sum(1 for g in gold if g == cls)})
    confs[name] = {
        "accuracy": round(acc, 4),
        "matrix": {(g, p): sum(1 for gg, pp in zip(gold, pred)
                                if gg == g and pp == p)
                   for g in ("Positive", "Negative")
                   for p in ("Positive", "Negative")}}


def main():
    df = pd.read_csv(ROOT / "data" / "hotel_reviews.csv")
    df["rating5"] = df["review_text"].astype(str).str.extract(PAT)[0]
    lab = df[df["rating5"].notna()].copy()
    lab["gold"] = ["Positive" if float(r) >= 3.5 else "Negative"
                   for r in lab["rating5"]]
    texts = [absa.clean_text(t) for t in lab["review_text"]]
    gold = list(lab["gold"])
    print(f"labelled reviews: {len(gold)} "
          f"({gold.count('Positive')} pos / {gold.count('Negative')} neg)")

    rows, confs = [], {}

    lex_pred = ["Positive" if absa.lexicon_score(t) >= 0 else "Negative"
                for t in texts]
    report("lexicon", gold, lex_pred, rows, confs)

    bert_note = ""
    try:
        import torch
        from transformers import (AutoModelForSequenceClassification,
                                  AutoTokenizer)
        mdir = ROOT / "models" / "bert-hotel-515k-final"
        tok = AutoTokenizer.from_pretrained(mdir)
        model = AutoModelForSequenceClassification.from_pretrained(mdir)
        model.eval()
        id2label = model.config.id2label or {}
        named = [k for k, v in id2label.items()
                 if "pos" in str(v).lower()]
        # Training notebook 10 defines label = (Reviewer_Score >= 7) as int,
        # i.e. 1 = positive, 0 = negative (config.json carries no id2label).
        pos_id = named[0] if named else 1
        bert_pred = []
        with torch.no_grad():
            for t in texts:
                enc = tok(t, return_tensors="pt", truncation=True,
                          max_length=256)
                out = model(**enc).logits.argmax(-1).item()
                bert_pred.append("Positive" if out == pos_id else "Negative")
        report("bert", gold, bert_pred, rows, confs)
    except Exception as e:
        bert_note = (f"BERT inference was NOT run in this environment "
                     f"({type(e).__name__}: {e}). The script runs it "
                     "automatically where torch + transformers are "
                     "installed. The headline BERT number remains the "
                     "Colab test-split accuracy 87.37% (notebooks 09-10).")
        print("BERT skipped:", e)

    out = pd.DataFrame(rows)
    out_path = ROOT / "evaluation" / "results" / "sentiment_evaluation.csv"
    out.to_csv(out_path, index=False)

    lines = ["# Sentiment Evaluation (Gap 8a)", "",
             f"Labelled set: **{len(gold)} real reviews** with an embedded "
             f"reviewer rating ({gold.count('Positive')} Positive / "
             f"{gold.count('Negative')} Negative; label = rating >= 3.5/5, "
             "matching the BERT training rule >= 7/10). Small and skewed - "
             "a cross-domain sanity check, not a new headline metric.", ""]
    for name, c in confs.items():
        m = c["matrix"]
        lines += [f"## {name} - accuracy {c['accuracy']}", "",
                  "| | pred Positive | pred Negative |", "|---|---|---|",
                  f"| gold Positive | {m[('Positive', 'Positive')]} "
                  f"| {m[('Positive', 'Negative')]} |",
                  f"| gold Negative | {m[('Negative', 'Positive')]} "
                  f"| {m[('Negative', 'Negative')]} |", ""]
    lines += ["| system | class | precision | recall | f1 | support |",
              "|---|---|---|---|---|---|"]
    for _, r in out.iterrows():
        lines.append(f"| {r['system']} | {r['class']} | {r['precision']} "
                     f"| {r['recall']} | {r['f1']} | {r['support']} |")
    if bert_note:
        lines += ["", bert_note]
    lines.append("")
    (ROOT / "evaluation" / "SENTIMENT_EVALUATION.md").write_text(
        "\n".join(lines))
    print(out.to_string(index=False))
    print(f"Saved: {out_path} and evaluation/SENTIMENT_EVALUATION.md")


if __name__ == "__main__":
    main()
