"""Aggregate per-review BERT scores into per-hotel sentiment.

Input : review_bert_scores.csv (review_hash, hotel_name, p_positive),
        produced by colab/11_bert_inference_515k.ipynb on Colab T4.
Output: data/global/hotel_bert_sentiment.csv, joined by the backend on
        Hotel_Name (exact strings from the HF dataset, as used in
        hotel515k_aggregated.csv):
            Hotel_Name, bert_positive_ratio, bert_mean_conf,
            n_reviews_scored, model_version, date_computed
  bert_positive_ratio = fraction of reviews with p_positive >= 0.5
  bert_mean_conf      = mean p_positive (0-1 sentiment strength)
The score-derived columns in hotel515k_aggregated.csv are never
overwritten; both signals are kept for the model-vs-score comparison.

Usage:
    python scripts/aggregate_bert_sentiment.py review_bert_scores.csv
    python scripts/aggregate_bert_sentiment.py review_bert_scores.csv out.csv
"""
import os
import sys
from datetime import date

import pandas as pd

MODEL_VERSION = 'bert-hotel-515k-final'


def main(inp, outp):
    df = pd.read_csv(inp)
    if not {'hotel_name', 'p_positive'}.issubset(df.columns):
        raise SystemExit('input must have hotel_name and p_positive columns')
    agg = df.groupby('hotel_name').agg(
        bert_positive_ratio=('p_positive', lambda s: (s >= 0.5).mean()),
        bert_mean_conf=('p_positive', 'mean'),
        n_reviews_scored=('p_positive', 'size'),
    ).reset_index().rename(columns={'hotel_name': 'Hotel_Name'})
    agg['model_version'] = MODEL_VERSION
    agg['date_computed'] = date.today().isoformat()
    agg = agg[['Hotel_Name', 'bert_positive_ratio', 'bert_mean_conf',
               'n_reviews_scored', 'model_version', 'date_computed']]
    os.makedirs(os.path.dirname(outp) or '.', exist_ok=True)
    agg.to_csv(outp, index=False)
    print(f'{len(agg):,} hotels, {len(df):,} reviews -> {outp}')


if __name__ == '__main__':
    inp = sys.argv[1] if len(sys.argv) > 1 else 'review_bert_scores.csv'
    outp = (sys.argv[2] if len(sys.argv) > 2
            else os.path.join('data', 'global', 'hotel_bert_sentiment.csv'))
    main(inp, outp)
