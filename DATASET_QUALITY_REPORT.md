# Dataset Quality Report — Intelligent Hotel Assistant (2026-12-10)

## Coverage, before and after the 2026-12-10 enrichment

| Metric | Before (2026-11-08) | After round 1 (2026-12-10) | After round 2 (2026-12-10) | After round 3 (2026-12-10) |
|---|---|---|---|---|
| Total Pakistani hotels | 1,483 | 1,483 | 1,483 | 1,483 |
| Active hotels (excl. closed + duplicates) | 1,482 | 1,482 | 1,478 | **1,461** |
| Rated hotels | 76 (5.1%) | 95 (6.4%) | 199 (13.4%) | **510 (34.4%)** |
| Priced hotels (PKR) | 64 (4.3%) | 73 (4.9%) | 112 (7.6%) | **214 (14.4%)** |
| Karachi rated | 0 | 11 | 12 | **91** |
| Islamabad rated | 5 | 5 | 5 | **134** |
| Lahore rated | 39 | 39 | 39 | **110** |
| Rawalpindi rated | 5 | 5 | 5 | **37** |
| Peshawar rated | 0 | 8 | 33 | **33** |
| Faisalabad rated | 4 | 4 | 40 | **40** |
| Multan rated | 4 | 4 | 27 | **27** |
| Murree rated | 4 | 4 | 19 | **19** |
| Bahawalpur rated | 15 | 15 | 19 | **19** |
| Hotels with aspect profiles | 28 | 28 | 28 | 28 |
| Hotels with verified amenities | 50 | 50 | 50 | 50 |
| Known amenity values (True + False) | 218 | 218 | 218 | 218 |
| Collected reviews | 82 (29 hotels) | 82 (29 hotels) | 82 (29 hotels) | 82 (29 hotels) |
| Global hotels | 1,492 | 1,492 | 1,492 | 1,492 |

Per-city rated hotels now (active): Lahore 110, Bahawalpur 19,
Karachi 89, Peshawar 33, Islamabad 130, Rawalpindi 37, Murree 19,
Multan 27, Faisalabad 39. Fourteen hotels are permanently closed
and eight rows are flagged duplicates, so 1,461 of 1,483 hotels
are active.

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

## The 2026-12-10 enrichment round 3 (four big cities)

- **Research**: 1,158 unrated hotels (Karachi 542, Islamabad 288,
  Lahore 193, Rawalpindi 135) checked against public listings by
  four city coordinators (17 chunk researchers); every filled value
  carries a source URL (`data/enrichment_research_2026-12-10_BATCH3_*.csv`,
  combined in `data/enrichment_research_2026-12-10_BATCH3_combined.csv`).
  A 13-hotel retry round added 2 more ratings (LHRX-058 Walton
  Guest Rooms 4.7/134 + PKR 6,500; ISB-235 Savoy Inn 4.3/7) and
  confirmed 11 hotels genuinely have no public rating.
- **Merged**: 318 hotels (311 new ratings, 101 new prices).
  Pipeline: `scripts/enrich_pakistani_hotels.py` (validates, backs
  up the CSV first, merges with provenance, reports skips) +
  `scripts/fix_catalogue_issues_2026-12-10_BATCH3.py` (renames,
  duplicate flags, closed flags).
- **Merge bug found and fixed in this round**: the combined file was
  first built with pandas, which wrote review counts and prices as
  floats ("134.0", "6500.0"); the merge script requires integer
  digits, so the first dry run merged only 4 rows. The file was
  rebuilt with the csv module (integers as "134"/"6500"), and a
  premature `--apply` (4 rows) was rolled back from the script's
  own backup before the correct apply. Lesson: never round-trip
  the research CSV through pandas without integer formatting.
- **Skipped honestly**: 840 researched hotels with no rating and no
  price found (mostly small guest houses, student/nursing hostels
  and private residences with no public listing, plus ~145
  restaurants/tea houses in Karachi alone whose food ratings were
  not used); 2 ratings dropped by the main agent (RWP-071, GRW-012
  — Staezy unverified listings with no review count, same rule as
  batch-3 KHI-078); 3 prices dropped (LHR-003, LHR-035, LHRX-011
  — no source URL recorded; KHI-254's price kept because its
  Bookin.pk URL was in the notes). LHRX-058's 4.7/134 was kept
  (Staezy, Google-sourced, review count present — same convention
  as batch-2 FSD-006) with the unverified caveat in its notes.
- **Catalogue fixes**: 6 new duplicate pairs flagged —
  KHI-435 → KHI-433 (same Ramada Plaza Airport; the list name
  "Ramadan Plaza" was a misreading), KHI-124 → KHI-123 (Cosy Inn,
  same Tripadvisor listing), ISB-015 → ISB-017 (Avari Xpress),
  ISB-128 → ISB-109 (Heaven Heights), ISB-135 → ISB-134 (Hotel
  One 7th Avenue), ISB-183 → ISB-182 (Milton Guest House). 11
  hotels flagged permanently closed (ISB-007, ISB-009, ISB-022,
  ISB-030, ISB-254, KHI-002, KHI-265, KHI-377, RWP-064, LHR-013,
  LHR-099). Ambiguous cases were NOT flagged: ISB-042, ISB-240
  (under construction), KHI-216, KHI-344, KHI-399, RWP-062,
  RWP-080 (restaurants or a different property).
- **KHI-433 rating upgrade**: batch-2 gave it 3.9/5 (49 reviews,
  Trip.com); batch-3 research on the same property (KHI-435's row)
  gave 4.5/5 (22,709 reviews, Google via Wanderlog) + PKR 32,351.
  The stronger source replaces the weaker one, with the old value
  logged in the fix script.
- **Effect**: rated 199 → 510, priced 112 → 214; blend P@5 1.000,
  P@10 0.783 → **0.967**, NDCG@10 0.905 → 0.924, MRR 1.000; RAG
  unchanged (Hit@5 0.833, MRR 0.771).

## Data-quality issues found (not yet fixed)

1. **Possible duplicate rows (unconfirmed)**: BWP-012 Pak Continental
   is likely the same hotel as GPB-010; BWP-002 PTDC Motel may now
   operate as LaTaska (already catalogued as BWP-005/GPB-003);
   PEW-010 Benizir Hostel looks like a misspelling of PEW-009. None
   flagged yet — each needs confirmation before any merge.
2. **Prices are dated snapshots**, not live rates. Each carries
   `price_snapshot_date` and `price_source`; the UI says "price not
   listed" rather than guessing when a price is missing.
3. **Coverage is still thin in the long tail**: 65.6% of hotels have
   no rating and 85.6% no price. The recommender treats unknowns as
   neutral (0.5), which is honest but limits ranking signal. The
   remaining 973 unrated hotels are mostly small guest houses,
   student hostels and private residences with no public listing —
   the audit's enrichment targets (1,200 ratings / 1,000 prices)
   are **not reached** and are not achievable without a paid API.
4. **Review text is thin**: 82 reviews across 29 hotels feed ABSA;
   the gold set (106 pairs) is skewed 95/7/4 Positive/Neutral/Negative.
5. **One legacy rating lacks a source URL**: GPB-003 Lataska Hotel
   Bahawalpur (4.6/5, 108 reviews, Google, collected 2026-10-16,
   `api_sourced`) has no recorded `source_url` — the only such row
   among the 510 rated hotels (all 427 `manual_research` ratings
   carry URLs). The value is kept as collected; attaching a
   present-day URL would misrepresent its provenance, so the gap
   is documented here instead of papered over.

## Provenance rules (standing)

- Every rating/price carries `source_platform`, `source_url`,
  `date_collected`, `verification_status` (`manual_research` for the
  Dec 2026 batch, `api_sourced` / `osm_unverified` for older rows).
- Unknown stays `Unknown`/NULL. Nothing is fabricated.
- The one deliberate exception: global (European) prices are simulated
  and every row is labelled `price_source = synthetic_demo`.
