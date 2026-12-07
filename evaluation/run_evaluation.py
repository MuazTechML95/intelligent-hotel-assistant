#!/usr/bin/env python3
"""Formal recommender evaluation — run 2026-11-08 per RECOMMENDER_EVAL_PLAN.md.

Method (proxy relevance, disclosed): no click data exists, so labels come
from the dataset itself.
  MUST: correct city; if the query states a budget, the hotel must have a
        known PKR price snapshot within it (unknown price = cannot confirm
        budget = not relevant; counted separately in the sensitivity note).
  THEN relevant if: normalized overall_rating >= 0.70  OR  the queried
        aspect's blended ABSA score >= 60.
  NOTE on the plan's ">= 7": the plan was written for a 10-point scale,
  but hotels_processed.csv stores Google-style ratings out of 5 (verified:
  min 3.48 / max 5.0, rating_scale column). The equivalent threshold
  0.70 of scale (= 3.5/5) is used. Graded relevance for NDCG: grade 2 if
  rating >= 0.85 of scale or queried aspect >= 75, else grade 1.
Labels use the BLEND aspect profiles as one fixed yardstick for all three
variants. Metrics: P@5, P@10, NDCG@10, MRR — per query and averaged.
Global ablation: recommend_global with the BERT sentiment CSV present
(Blend A ON) vs absent (OFF), run as subprocesses in two trees."""
import json, math, os, subprocess, sys
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
os.chdir(ROOT)
from hotel_assistant import data_loader, query_parser as qp
from hotel_assistant import recommender

OUT_DIR = os.path.join(ROOT, 'evaluation', 'results')
os.makedirs(OUT_DIR, exist_ok=True)

QUERIES = [
    "hotels in Lahore under 30000", "5 star hotel in Karachi",
    "budget hotel in Bahawalpur", "hotel with good food in Lahore",
    "clean hotel in Islamabad", "hotel in Murree",
    "luxury hotel in Islamabad under 60000", "hotel in Peshawar",
    "family hotel in Multan", "hotel with good staff in Karachi",
    "cheap hotel in Faisalabad", "hotel in Rawalpindi under 20000",
]

HOTELS = data_loader.load_hotels()
BASE = data_loader.load_aspect_sentiment()
TRANS = data_loader.load_aspect_transformer()
BLEND = data_loader.load_aspect_blend(w_transformer=0.6, df_base=BASE, df_trans=TRANS)
VARIANTS = {'blend': BLEND, 'transformer': TRANS, 'baseline': BASE}

# rating normalization (dataset stores ratings out of 5; rating_scale column)
def norm_rating(row):
    r = row.get('overall_rating')
    if pd.isna(r):
        return None
    s = row.get('rating_scale')
    s = float(s) if pd.notna(s) else 5.0
    return float(r) / s

hotel_by_id = HOTELS.set_index('hotel_id')
blend_profiles = {}
for (hid, aspect), score in BLEND.groupby(['hotel_id', 'aspect'])['sentiment_score'].mean().items():
    blend_profiles.setdefault(hid, {})[aspect] = float(score)

def grade_for(hotel_id, parsed):
    """Returns (grade, reason). Grade 0/1/2 per the disclosed proxy rule."""
    if hotel_id not in hotel_by_id.index:
        return 0, 'unknown hotel'
    row = hotel_by_id.loc[hotel_id]
    if str(row['city']).lower() != str(parsed['city']).lower():
        return 0, 'wrong city'
    if parsed.get('max_price'):
        p = row.get('price_pkr_snapshot')
        if pd.isna(p):
            return 0, 'budget unverifiable (no price data)'
        if float(p) > parsed['max_price']:
            return 0, 'over budget'
    nr = norm_rating(row)
    if nr is not None and nr >= 0.70:
        return (2 if nr >= 0.85 else 1), f'rating {nr:.2f} of scale'
    af = parsed.get('aspect_focus')
    if af:
        sc = blend_profiles.get(hotel_id, {}).get(af)
        if sc is not None and sc >= 60:
            return (2 if sc >= 75 else 1), f'aspect {af} {sc:.0f}'
    return 0, 'below quality threshold / no data'

def p_at_k(grades, k):
    return sum(1 for g in grades[:k] if g > 0) / k

def ndcg_at_k(grades, k, ideal_pool_grades):
    """NDCG@k with the ideal ranking taken from the WHOLE candidate pool
    (every hotel in the query city graded by the same rule) — not from the
    returned list itself, which would inflate the score."""
    g = grades[:k]
    dcg = sum((2 ** x - 1) / math.log2(i + 2) for i, x in enumerate(g))
    ideal = sorted(ideal_pool_grades, reverse=True)[:k]
    idcg = sum((2 ** x - 1) / math.log2(i + 2) for i, x in enumerate(ideal))
    return dcg / idcg if idcg > 0 else 0.0

def mrr(grades):
    for i, g in enumerate(grades):
        if g > 0:
            return 1.0 / (i + 1)
    return 0.0

detail, summary = [], []
for qi, q in enumerate(QUERIES, 1):
    parsed = qp.parse(q)
    pool_grades = [grade_for(hid, parsed)[0] for hid in HOTELS['hotel_id']
                   if str(hotel_by_id.loc[hid, 'city']).lower() == str(parsed['city']).lower()]
    for vname, frame in VARIANTS.items():
        out = recommender.recommend(
            HOTELS, frame, city=parsed['city'], max_price=parsed['max_price'],
            min_price=parsed['min_price'], min_rating=parsed['min_rating'],
            prefer_tier=parsed['prefer_tier'], aspect_focus=parsed['aspect_focus'],
            top_n=10)
        grades = []
        for rank, (_, r) in enumerate(out.iterrows(), 1):
            g, reason = grade_for(r['hotel_id'], parsed)
            grades.append(g)
            detail.append({'query_no': qi, 'query': q, 'variant': vname,
                           'rank': rank, 'hotel_id': r['hotel_id'],
                           'hotel_name': r['hotel_name'], 'city': r['city'],
                           'score': round(float(r['score']), 4),
                           'grade': g, 'label_reason': reason})
        summary.append({'query_no': qi, 'query': q, 'variant': vname,
                        'n_results': len(out),
                        'P@5': round(p_at_k(grades, 5), 3),
                        'P@10': round(p_at_k(grades, 10), 3),
                        'NDCG@10': round(ndcg_at_k(grades, 10, pool_grades), 3),
                        'MRR': round(mrr(grades), 3)})

det = pd.DataFrame(detail); summ = pd.DataFrame(summary)
det.to_csv(os.path.join(OUT_DIR, 'pakistani_eval_detail.csv'), index=False)
summ.to_csv(os.path.join(OUT_DIR, 'pakistani_eval_summary.csv'), index=False)
means = summ.groupby('variant')[['P@5', 'P@10', 'NDCG@10', 'MRR']].mean().round(3)
print('=== PAKISTANI — mean metrics per variant (12 queries) ===')
print(means.to_string())
print('\n=== per-query (blend) ===')
print(summ[summ.variant == 'blend'][['query_no', 'n_results', 'P@5', 'P@10', 'NDCG@10', 'MRR']].to_string(index=False))
nopx = det[(det.label_reason.str.contains('no price data')) & (det.variant == 'blend')]
print(f'\nSensitivity: blend top-10 slots excluded ONLY for missing price data: {len(nopx)} of {len(det[det.variant=="blend"])}')

# ---------- global BERT ablation ----------
SNIPPET = r'''
import json, sys, os
sys.path.insert(0, os.path.join(os.getcwd(), 'src'))
from hotel_assistant import global_data as gd
res = {}
frame = gd.load_global()
score_by_name = dict(zip(frame['Hotel_Name'], frame['avg_reviewer_score']))
for c in ['United Kingdom', 'France', 'Spain', 'Italy', 'Austria', 'Netherlands']:
    out = gd.recommend_global(country=c, top_n=10)
    rows = [{'name': r['hotel_name'], 'score': round(float(r['score']), 4),
             'rel': 1 if score_by_name.get(r['hotel_name'], 0) >= 7.5 else 0}
            for _, r in out.iterrows()]
    res[c] = rows
print(json.dumps(res))
'''
snippet_path = os.path.join(OUT_DIR, '_global_eval.py')
with open(snippet_path, 'w') as f:
    f.write(SNIPPET)
on = subprocess.run([sys.executable, snippet_path], cwd=ROOT, capture_output=True, text=True)
res_on = json.loads(on.stdout.strip().splitlines()[-1]) if on.returncode == 0 else {}
if not res_on:
    print('\n[global ON run failed]', on.stderr[-500:])

import shutil, tempfile
tmp = tempfile.mkdtemp(prefix='fyp_nobert_')
shutil.copytree(os.path.join(ROOT, 'src'), os.path.join(tmp, 'src'))
os.makedirs(os.path.join(tmp, 'data', 'global'))
for fn in os.listdir(os.path.join(ROOT, 'data', 'global')):
    if fn != 'hotel_bert_sentiment.csv':
        shutil.copy2(os.path.join(ROOT, 'data', 'global', fn), os.path.join(tmp, 'data', 'global', fn))
off = subprocess.run([sys.executable, snippet_path], cwd=tmp, capture_output=True, text=True)
res_off = json.loads(off.stdout.strip().splitlines()[-1]) if off.returncode == 0 else {}
if not res_off:
    print('\n[global OFF run failed]', off.stderr[-500:])

ablation = []
for c in res_on:
    names_on = [r['name'] for r in res_on[c]]; names_off = [r['name'] for r in res_off.get(c, [])]
    overlap = len(set(names_on) & set(names_off))
    p10_on = sum(r['rel'] for r in res_on[c]) / 10
    p10_off = sum(r['rel'] for r in res_off.get(c, [])) / 10
    ablation.append({'country': c, 'top10_overlap': overlap, 'P@10_BERT_on': p10_on, 'P@10_BERT_off': p10_off})
    det_rows = [{'country': c, 'bert': b, 'rank': i + 1, 'hotel_name': r['name'], 'score': r['score'], 'relevant_proxy': r['rel']}
                for b, src in (('on', res_on[c]), ('off', res_off.get(c, []))) for i, r in enumerate(src)]
    pd.DataFrame(det_rows).to_csv(os.path.join(OUT_DIR, f'global_ablation_{c.replace(" ", "_")}.csv'), index=False)
abl = pd.DataFrame(ablation)
abl.to_csv(os.path.join(OUT_DIR, 'global_ablation_summary.csv'), index=False)
print('\n=== GLOBAL — BERT ablation (Blend A on vs off) ===')
print(abl.to_string(index=False) if not abl.empty else 'no data')
shutil.rmtree(tmp, ignore_errors=True)
print('\nDONE. Files in', OUT_DIR)
