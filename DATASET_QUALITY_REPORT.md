# Dataset Quality Report — Intelligent Hotel Assistant (2026-12-10)

## Coverage, before and after the 2026-12-10 enrichment

| Metric | Before (2026-11-08) | After round 1 (2026-12-10) | After round 2 (2026-12-10) |
|---|---|---|---|
| Total Pakistani hotels | 1,483 | 1,483 | 1,483 |
| Active hotels (excl. closed + duplicates) | 1,482 | 1,482 | **1,478** |
| Rated hotels | 76 (5.1%) | 95 (6.4%) | **199 (13.4%)** |
| Priced hotels (PKR) | 64 (4.3%) | 73 (4.9%) | **112 (7.6%)** |
| Karachi rated | 0 | 11 | **12** |
| Peshawar rated | 0 | 8 | **33** |
| Faisalabad rated | 4 | 4 | **40** |
| Multan rated | 4 | 4 | **27** |
| Murree rated | 4 | 4 | **19** |
| Bahawalpur rated | 15 | 15 | **19** |
| Hotels with aspect profiles | 28 | 28 | 28 |
| Hotels with verified amenities | 50 | 50 | 50 |
| Known amenity values (True + False) | 218 | 218 | 218 |
| Collected reviews | 82 (29 hotels) | 82 (29 hotels) | 82 (29 hotels) |
| Global hotels | 1,492 | 1,492 | 1,492 |

Per-city rated hotels now: Lahore 39, Bahawalpur 19, Karachi 12,
Peshawar 33, Islamabad 5, Rawalpindi 5, Murree 19, Multan 27,
Faisalabad 40. Three hotels are permanently closed (BWP-004 Grand
Regency, MUR-008 Lady Roberts Mess, PEW-073 Khalil Comrade Hostel)
and two rows are flagged duplicates (KHI-293 "Marriot Hotel",
FSD-012 Best Western), so 1,478 of 1,483 hotels are active.

## The 2026-12-10 enrichment round

- **Research**: 24 hotels in the catalogue (14 Karachi + 10 Peshawar)
  checked against public listings; every filled value carries a source
  URL (`data/enrichment_research_2026-12-10.csv`).
- **Merged**: 20 hotels (19 ratings, 9 new prices, 3 prices updated
  by newer dated observations). Pipeline:
  `scripts/enrich_pakistani_hotels.py` (validates, backs up the CSV
  first, merges with provenance, reports skips).
- **Skipped honestly**: 12 famous hotels not in the catalogue
  (e.g. Regent Plaza, Metropole, Fort Continental Peshawar — the
  last one's figures are in the research CSV notes only, not recorded
  as values); 4 researched hotels with no rating and no price found;
  2 duplicate catalogue rows left untouched.
- **One price refused**: Rose Hotel Peshawar PKR 6,000 — the source
  (Staezy) labels its own listing unverified. The rating merged; the
  price did not.
- **Mixed-source rating**: Shawal Hotel Peshawar 4.0 (32 reviews) is
  a BookQayam rating, not Google — recorded with
  `source_platform = BookQayam`, not hidden.
- **Renames**: Emaraat Hotel Peshawar is now Empire Hotel Peshawar
  (Google shows 4.7 / 3,289); Serena Peshawar is the former Pearl
  Continental Peshawar — distinct from PEW-072 Zaver Pearl
  Continental. Mazeban matched to Google's "meZban hotel and
  restaurant" (spelling variant).

## The 2026-12-10 enrichment round 2 (five smaller cities)

- **Research**: 228 unrated hotels (Bahawalpur 16, Murree 27, Multan
  41, Faisalabad 76, Peshawar 68) checked against public listings by
  five research agents; every filled value carries a source URL
  (`data/enrichment_research_2026-12-10_BATCH2_*.csv`, combined in
  `data/enrichment_research_2026-12-10_BATCH2_combined.csv`). A
  10-hotel retry round confirmed 2 more ratings (FSD-041 4.4,
  FSD-042 3.9) and confirmed 8 hotels genuinely have no public
  rating.
- **Merged**: 103 hotels (103 new ratings, 39 new prices, 1 price
  updated: BWP-012 Pak Continental 4,860 → 9,000) plus KHI-433
  (3.9/5, Trip.com) from the catalogue-fix script. Pipeline:
  `scripts/enrich_pakistani_hotels.py` (validates, backs up the CSV
  first, merges with provenance, reports skips) +
  `scripts/fix_catalogue_issues_2026-12-10.py` (renames, duplicate
  flags, closed flags).
- **Skipped honestly**: 113 researched hotels with no rating and no
  price found (mostly student/nursing hostels and small guest houses
  with no public listing); 12 rows dropped on quality grounds —
  6 Faisalabad CAUTION rows (a restaurant, a booking agency, a
  computer plaza, a 10-point-scale rating, an unconfirmed listing),
  2 low-confidence maps.me ratings (MUX-002, MUX-004 — the 0.5
  especially), 3 Peshawar banquet halls whose ratings are not hotel
  ratings (PEW-007, PEW-023, PEW-059), and PEW-073 (permanently
  closed). MUX-029's price was dropped (expired 30 Nov 2026); its
  rating merged. Price ranges were merged at their lower bound with
  the full range recorded in the notes.
- **Catalogue fixes**: KHI-293 "Marriot Hotel" is a duplicate of
  KHI-294 (same coordinates, ~7 m apart) — flagged
  `duplicate_of_KHI-294`. FSD-012 is the same Best Western property
  as FSD-011 — flagged `duplicate_of_FSD-011`. KHI-433 "Ramada" is
  **not** a duplicate of KHI-432: the two Ramadas are different
  properties ~12 km apart — KHI-432 is Ramada by Wyndham Karachi
  Creek (DHA Phase VIII) and KHI-433 is Ramada Plaza by Wyndham
  Karachi Airport (Star Avenue, Terminal 1); both renamed.
  BWP-003, the unnamed hotel, was identified as **Qatar Hotel
  Bahawalpur** (4.0, 820 reviews, PKR 4,950) — no hotel is unnamed
  anymore. MUR-008 Lady Roberts Mess and PEW-073 Khalil Comrade
  Hostel are permanently closed and now flagged like BWP-004.
  Duplicate rows are excluded from search, chat, recommendations,
  evaluation and the active counts by a `duplicate_of` filter
  (`backend/main.py`, `agent.py`, `recommender.py`).
- **Effect**: rated 95 → 199, priced 73 → 112; blend P@10 0.608 →
  **0.783 (SDD 0.70 target met for the first time)**, NDCG@10 0.933
  → 0.905, MRR 1.000; RAG unchanged (Hit@5 0.833).

## Data-quality issues found (not yet fixed)

1. **Possible duplicate rows (unconfirmed)**: BWP-012 Pak Continental
   is likely the same hotel as GPB-010; BWP-002 PTDC Motel may now
   operate as LaTaska (already catalogued as BWP-005/GPB-003);
   PEW-010 Benizir Hostel looks like a misspelling of PEW-009. None
   flagged yet — each needs confirmation before any merge.
2. **Prices are dated snapshots**, not live rates. Each carries
   `price_snapshot_date` and `price_source`; the UI says "price not
   listed" rather than guessing when a price is missing.
3. **Coverage is still thin**: 86.6% of hotels have no rating and
   92.4% no price. The recommender treats unknowns as neutral (0.5),
   which is honest but limits ranking signal. The audit's enrichment
   targets (1,200 ratings / 1,000 prices) are **not reached** — the
   remaining gap is the big cities: Karachi 544, Islamabad 288,
   Lahore 193 and Rawalpindi 135 hotels still unrated (1,160 total).
4. **Review text is thin**: 82 reviews across 29 hotels feed ABSA;
   the gold set (106 pairs) is skewed 95/7/4 Positive/Neutral/Negative.

## Provenance rules (standing)

- Every rating/price carries `source_platform`, `source_url`,
  `date_collected`, `verification_status` (`manual_research` for the
  Dec 2026 batch, `api_sourced` / `osm_unverified` for older rows).
- Unknown stays `Unknown`/NULL. Nothing is fabricated.
- The one deliberate exception: global (European) prices are simulated
  and every row is labelled `price_source = synthetic_demo`.
