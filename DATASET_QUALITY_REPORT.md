# Dataset Quality Report — Intelligent Hotel Assistant (2026-12-10)

## Coverage, before and after the 2026-12-10 enrichment

| Metric | Before (2026-11-08) | After (2026-12-10) |
|---|---|---|
| Total Pakistani hotels | 1,483 | 1,483 |
| Rated hotels | 76 (5.1%) | **95 (6.4%)** |
| Priced hotels (PKR) | 64 (4.3%) | **73 (4.9%)** |
| Karachi rated | 0 | **11** |
| Peshawar rated | 0 | **8** |
| Hotels with aspect profiles | 28 | 28 |
| Hotels with verified amenities | 50 | 50 |
| Known amenity values (True + False) | 218 | 218 |
| Collected reviews | 82 (29 hotels) | 82 (29 hotels) |
| Global hotels | 1,492 | 1,492 |

Per-city rated hotels now: Lahore 39, Bahawalpur 15, Karachi 11,
Peshawar 8, Islamabad 5, Rawalpindi 5, Murree 4, Multan 4,
Faisalabad 4. One hotel (BWP-004 Grand Regency) is permanently
closed and excluded everywhere.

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

## Data-quality issues found (not yet fixed)

1. **Duplicate catalogue rows**: KHI-293 "Marriot Hotel" (typo) duplicates
   KHI-294 Marriott Hotel; KHI-433 "Ramada" duplicates KHI-432 Ramada.
   Only the canonical row was enriched. Deduplication is future work.
2. **BWP-003 is unnamed** ("Unnamed hotel") — no reliable name found.
3. **Prices are dated snapshots**, not live rates. Each carries
   `price_snapshot_date` and `price_source`; the UI says "price not
   listed" rather than guessing when a price is missing.
4. **Coverage is still thin**: 93.6% of hotels have no rating and
   95.1% no price. The recommender treats unknowns as neutral (0.5),
   which is honest but limits ranking signal. The audit's enrichment
   targets (1,200 ratings / 1,000 prices) are **not reached** and are
   not achievable without a paid API or months of manual work.
5. **Review text is thin**: 82 reviews across 29 hotels feed ABSA;
   the gold set (106 pairs) is skewed 95/7/4 Positive/Neutral/Negative.

## Provenance rules (standing)

- Every rating/price carries `source_platform`, `source_url`,
  `date_collected`, `verification_status` (`manual_research` for the
  Dec 2026 batch, `api_sourced` / `osm_unverified` for older rows).
- Unknown stays `Unknown`/NULL. Nothing is fabricated.
- The one deliberate exception: global (European) prices are simulated
  and every row is labelled `price_source = synthetic_demo`.
