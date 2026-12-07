# Frontend Bug Fix Report — 2026-10-20

## Root cause of the "blank screen / search not working"
**`frontend/src/utils.js` — `stars()` crashed the whole app.**
Global hotels use a 0–10 rating scale (e.g. 9.5). The function assumed 0–5:
`'☆'.repeat(5 - Math.round(9.5))` → `repeat(-4)` → **RangeError**, which
unmounted the entire React tree the moment global results rendered.
Pakistani results (0–5) worked, global results = blank screen.
**Fix:** normalize ratings > 5 by /2 and clamp to [0, 5]. Verified safe for
every value 0–10 plus empty/null/garbage inputs.

## All fixes
1. **utils.js `stars()`** — crash fix above (affected HotelCard + HotelModal).
2. **HotelModal.jsx error handling** — it checked `d.error`, but FastAPI
   errors return `{detail: ...}` with HTTP 404, so bad ids rendered a broken
   empty modal. Now checks `r.ok` and shows "Could not load hotel details."
3. **HotelModal.jsx** — global rating was labeled "/5" (showed "9.5/5").
   Now shows the real scale ("/10" for global). Address line now also uses
   the global `address` field.
4. **HotelModal.jsx** — "Facilities" heading rendered even when a hotel has
   no facility data (all global hotels). Section now hidden when empty.
5. **House icon (🏨) in the header** — the icon sat inside the hero title
   whose CSS uses `background-clip: text` + transparent color, which makes
   emoji invisible/broken. Icon moved to its own `.brand-icon` span beside
   the gradient title text, flex-aligned in the header; gradient moved to a
   `.grad-text` span. (SearchPanel.jsx + styles.css)
6. **Dataset (global) query search** — global mode had NO query box, so
   dataset search was filter-only. Now:
   - SearchPanel shows the query input in both modes (global placeholder:
     "Hotels in Italy"…); duplicate "Rank hotels" button removed.
   - App.jsx sends the typed query in global mode (it was hardcoded to '').
   - Backend `/recommend` extracts a country from the query text
     ("Hotels in Italy" → Italy, "Best hotels in France" → France);
     no country in query → ranks all countries. A "Country from your query"
     line confirms what was understood.
7. **App.jsx labels** — results header said "Global dataset (40k)" (stale);
   now "Global · 515K reviews · 1,492 hotels · BERT ABSA (111 aspects)".
   Aspect-model label no longer shown in global mode. Empty-state example
   queries are dataset-aware (global shows country examples).

## Known behavior (not a bug)
Budget queries ("under 30000") also include hotels whose price is unknown —
only 23 of 1,483 Pakistani hotels have verified prices, so strict filtering
would empty most searches. Known prices always respect the budget; unknown
ones are labeled "Price unknown" on the card. A `strict_price` option exists
in the recommender if strict behavior is ever wanted.

## Testing (all executed, not claimed)
- Frontend production build: PASS
- `stars()` unit check in Node across 0–10 + edge cases: PASS (no crash)
- Test A main search (Pakistani): PASS — 9 results, city parsed, budget ok
- Test B dataset search (global): PASS — Italy/France extraction, fallback
- Test C house icon: fixed structurally (emoji removed from clipped text);
  visual check = open the app header after `npm run dev`
- Test D backend connectivity: PASS — /health, both detail endpoints, 404
- Test E regression: PASS — /chat and /search (RAG) still work

---

# Round 2 — Recommendation clarity (2026-10-20, user feedback)

User could not tell whether the app even had a recommendation feature, and
found the 3-way aspect-source selector confusing. Changes:

1. **Results are now labeled as recommendations** — heading changed from
   "9 hotels found" to "🏆 Top 9 recommendations for you", with a sub-line
   naming the model used and what the match score combines (rating +
   sentiment + value). Search button renamed to "✨ Get recommendations".
   Empty state heading: "Personalized hotel recommendations".
2. **Pakistani model selector simplified to 2 options** — "🔮 Hybrid
   Recommender" (default; the FYP's recommender) and "🤖 DeBERTa-v3 (single
   model)", under a visible "Model" label. The Lexicon baseline pill was
   removed from the UI; it remains available via the API
   (`aspect_source=baseline`) for the report's model comparison.
3. Global results sub-line now states the ranking signals (rating, guest
   sentiment, review volume) instead of only the ABSA badge.

---

# Round 3 — Enrichment + visual upgrade + theme (2026-10-20, user instructions)

1. **Pakistani enrichment (real data):** published web rates collected for
   Lahore & Bahawalpur — priced hotels 23 -> 38, rated 40 -> 50. Every value
   carries price_source + snapshot date; only empty fields filled
   (ENRICHMENT_LOG.md). ChromaDB index rebuilt on the updated dataset.
2. **Global simulated prices:** per-country currency amounts (£/€) generated
   from hotel score/volume, every row labelled price_source=synthetic_demo;
   UI formats them via fmtPrice() with the correct currency symbol.
3. **Visual upgrade:** 12-gradient multicolor card palette, animated
   multicolor frame on the search panel, gradient primary button, tiered
   score-badge colors, gradient rule under the results header.
4. **Dark / light theme:** corner toggle button, persisted in localStorage,
   full light palette via [data-theme="light"] overrides.
5. **ErrorBoundary:** results grid wrapped so a component error shows a
   retry panel instead of unmounting the app (blank-page class of bug).
