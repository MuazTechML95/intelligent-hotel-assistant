# Explanation — "why this hotel?" (version 1.0, 2026-12-10)

Used when the user asks why a hotel was recommended, or as the
expandable "Why this hotel?" text in the frontend. The per-factor
scores come from the recommender output columns `score_rating`,
`score_aspects`, `score_value`, `score_tier`, `score_cosine`,
`score_cf` (weights: rating 0.35, aspects 0.30, value 0.20,
tier 0.15; cosine preference match adds 0.10 when an aspect focus
is given).

## Template

Hotel: {{hotel_name}} ({{hotel_id}}), final score {{final_score}}

Factor scores (0-1):
- rating: {{score_rating}} (weight 0.35)
- aspects: {{score_aspects}} (weight 0.30)
- value: {{score_value}} (weight 0.20)
- tier: {{score_tier}} (weight 0.15)
- preference match (cosine): {{score_cosine}} (weight 0.10, only when an aspect focus was given)
- collaborative filtering: {{score_cf}} (only when a session profile was used)

Answer in English only, in plain words: which factor helped the
most, which factor held it back, and what is unknown about this
hotel (no rating recorded / no price recorded / no aspect profile).
One factor per line, no jargon. If a factor score is missing, say
"not recorded" instead of showing 0.
