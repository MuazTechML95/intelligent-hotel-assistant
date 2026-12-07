# ABSA Evaluation (Gap 4) - lexicon ABSA vs hand labels

Gold set: **106 (clause, aspect) pairs** from real collected reviews (data/hotel_reviews.csv), hand-labelled for this evaluation (single annotator).

Distribution: {'Positive': 95, 'Neutral': 7, 'Negative': 4} - skewed because the collected reviews are mostly high-rated; stated openly.

**Overall accuracy: 0.8962**

| class | precision | recall | f1 | support |
|---|---|---|---|---|
| Positive | 0.9667 | 0.9158 | 0.9405 | 95 |
| Neutral | 0.3333 | 0.5714 | 0.4211 | 7 |
| Negative | 1.0 | 1.0 | 1.0 | 4 |

Per-aspect accuracy:

| aspect | accuracy | n |
|---|---|---|
| cleanliness | 1.0000 | 15 |
| food | 0.8000 | 5 |
| location | 0.7500 | 8 |
| room | 0.9423 | 52 |
| staff | 0.7500 | 20 |
| value | 1.0000 | 6 |

Confusion (gold -> predicted):

- Neutral -> Positive: 3
- Positive -> Neutral: 8

Limits: single annotator; the Negative class has only 4 examples, so its metrics are indicative only. The blend used in production also includes the DeBERTa-v3 transformer scores (hotel level, data/hotel_aspect_transformer.csv).
