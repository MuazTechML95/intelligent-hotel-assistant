# BERT Integration Plan — post Notebook 06 (PREPARED, DO NOT EXECUTE YET)

> **SUPERSEDED 2026-10-20.** This plan covered the old notebook-06 stage
> (DeBERTa-v3 ABSA comparison on 82 Pakistani reviews). That stage is DONE:
> the 65.5%-agreement comparison ran and the blend (0.4 baseline + 0.6
> transformer) is live via the `aspect_source` API parameter. Do not execute
> the steps below. The remaining stage — running the trained
> `bert-hotel-515k-final` model over all 491K global reviews and blending it
> into the recommender — is planned in `BERT_515K_INFERENCE_PLAN.md` and
> still awaits the owner's go-ahead.

Trigger: Muhammad Muaz reports Colab Notebook 06 training succeeded and shares
`absa_comparison.csv` (saved by the notebook to his Drive at
`/content/drive/MyDrive/absa_comparison.csv`).

## What the notebook produces (verified 2026-10-16 from colab/06_bert_absa_finetune.ipynb)

- `bert_aspect_predictions.csv`: hotel_id, aspect, bert_label (Positive/Neutral/Negative),
  bert_conf — one row per (hotel, aspect) for the 6 aspects
  [food, cleanliness, staff, location, room, value] over the 82 live reviews.
- `absa_comparison.csv`: baseline 6-aspect rows (from `hotel_aspect_sentiment.csv`,
  `overall` rows already excluded) LEFT-merged with the BERT predictions, plus
  printed agreement % and the disagreement list.
- Notebook's own closing line already promises: "Agla step: absa_comparison.csv
  mujhe bhej do, me recommender me BERT scores integrate kar dunga."

## Current recommender input schema (data/hotel_aspect_sentiment.csv)

hotel_id, aspect, sentiment_label, sentiment_score, confidence, review_count,
model_version, date_computed
- Baseline rows use model_version = `baseline-lexicon-v1`, sentiment_score on a
  0–100 scale (e.g. Positive 91.7 with confidence 0.67; Neutral 50.0).
- `src/hotel_assistant/recommender.py` groups by (hotel_id, aspect) and averages
  sentiment_score — so any new rows with the same schema plug in cleanly.

## Integration steps (when the file arrives)

1. Place the received `absa_comparison.csv` in `data/raw/` (keep the original untouched).
2. Build `data/hotel_aspect_sentiment_bert.csv` — same schema, one row per
   (hotel_id, aspect):
   - sentiment_label = bert_label; map ERROR rows to Neutral with confidence 0
     (never drop — provenance).
   - sentiment_score on the same 0–100 scale: Positive → 50 + 50*bert_conf,
     Neutral → 50.0, Negative → 50 − 50*bert_conf.
   - confidence = bert_conf; review_count = baseline row's review_count;
     model_version = `deberta-v3-absa-v1.1-finetuned-restaurant14`;
     date_computed = receipt date.
3. DO NOT overwrite `hotel_aspect_sentiment.csv` — the FYP report's baseline-vs-BERT
   comparison table needs both. Keep both files; add a loader flag instead.
4. `src/hotel_assistant/data_loader.py`: add `model='bert'|'baseline'` parameter
   (default baseline until he approves the switch); recommender stays unchanged.
5. Smoke test: run the same `/recommend` query used before
   (`Lahore me 40000 se kam hotel`) under both models; record top-5 diff and the
   notebook's agreement % for the report.
6. Update `data_dictionary.csv` with the new file + columns; refresh
   `hotel_dataset_final.zip`; upload refreshed package to Drive (trash old copy).
7. Report back in short Roman Urdu: agreement %, 2–3 interesting disagreements
   (BERT ne kya pakra jo baseline ne miss kiya), and the before/after top-5 for
   one query. End with the choice: baseline rakhein ya BERT par switch karein
   (default recommendation: BERT, with reasons).

## Boundaries

- Start only after HIS explicit handoff of the file (he runs Colab himself —
  agreed split). No new notebook/stage without his go-ahead otherwise.
- If bert_label values contain anything outside Positive/Neutral/Negative/ERROR,
  stop and ask — do not invent a mapping.
