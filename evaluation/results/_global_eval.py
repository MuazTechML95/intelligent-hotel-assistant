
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
