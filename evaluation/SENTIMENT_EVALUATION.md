# Sentiment Evaluation (Gap 8a)

Labelled set: **35 real reviews** with an embedded reviewer rating (31 Positive / 4 Negative; label = rating >= 3.5/5, matching the BERT training rule >= 7/10). Small and skewed - a cross-domain sanity check, not a new headline metric.

## lexicon - accuracy 0.9429

| | pred Positive | pred Negative |
|---|---|---|
| gold Positive | 31 | 0 |
| gold Negative | 2 | 2 |

## bert - accuracy 0.8857

| | pred Positive | pred Negative |
|---|---|---|
| gold Positive | 31 | 0 |
| gold Negative | 4 | 0 |

| system | class | precision | recall | f1 | support |
|---|---|---|---|---|---|
| lexicon | Positive | 0.9394 | 1.0 | 0.9688 | 31 |
| lexicon | Negative | 1.0 | 0.5 | 0.6667 | 4 |
| bert | Positive | 0.8857 | 1.0 | 0.9394 | 31 |
| bert | Negative | 0.0 | 0.0 | 0.0 | 4 |
