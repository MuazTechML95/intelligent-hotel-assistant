# Dual-Dataset Report: Problems Found & Solved

The app supports two datasets via the 🇵🇰/🌍 toggle. This document records every
data problem found during testing and how it was fixed — for the FYP report's
methodology/data-quality section.

## Dataset A — Pakistani (1,483 hotels, 9 cities)

| # | Problem | Impact | Fix |
|---|---------|--------|-----|
| 1 | Only 23 rows had exact PKR prices | Budget filter unusable for most hotels | `price_tier` fallback (1–4 scale); UI shows "Price unknown" honestly, never fabricated |
| 2 | Grand Regency (BWP-004) permanently closed | Would recommend a dead hotel | `verification_status` exclusion filter on all paths (recommender, /hotels, RAG, agent) |
| 3 | `localhost` resolves to IPv6 on Windows, uvicorn on IPv4 | Blank page / connection failed | All URLs use `127.0.0.1`; `vite.config.js` binds dev server to IPv4 |
| 4 | Stale `dist/` in zip predated the no-auto-search fix | Hotels showed on page load | Rebuilt zip with fresh `dist/`; verified empty-state on load |
| 5 | `/hotels/{id}` returned 200 + error body for bad IDs | Frontend couldn't detect missing hotels | Now raises proper HTTP 404 |

## Dataset B — Global (1,492 hotels, 515K reviews, Europe)

Source: https://huggingface.co/datasets/Dricz/515k-Hotel-Reviews-In-Europe

| # | Problem | Impact | Fix |
|---|---------|--------|-----|
| 1 | **No prices** (no public review dataset has them) | Budget filter meaningless | `price_pkr = None`; budget input hidden in global mode; "Price unknown" shown honestly |
| 2 | Country not a column (only address) | Country filter impossible | Country extracted from hotel address (last word) |
| 3 | 515K rows too big for the zip | 66MB parquet won't fit | Per-hotel aggregation (1.4MB CSV) ships in zip; raw parquet via download link in `data/global/SOURCE.txt` |
| 4 | Review text per hotel needed for RAG/BERT | Can't load 515K rows in app | Top-3 sample reviews per hotel stored in aggregated CSV |

**Why this dataset:** 515K real reviews = BERT can actually be trained on it
(sentiment/ABSA). Real hotel names (1,492). One dataset covers the full
pipeline: BERT training → aggregation → recommendation (all 4 notebooks).

## Honest comparison (for the report)

| | Pakistani | Global |
|---|---|---|
| Size | 1,483 hotels | 1,492 hotels / 515K reviews |
| Geography | 9 Pakistan cities | 6 European countries (UK, France, Spain, Italy, Austria, Netherlands) |
| Names | ✅ real | ✅ real |
| Prices | ✅ PKR (23 exact + tiers) | ❌ none (no public dataset has them) |
| ABSA/BERT | ✅ DeBERTa-v3, 29 hotels | ✅ 515K reviews — BERT trainable |
| Best for | Real Pakistani users | BERT training, scale demo, methodology |

**Conclusion:** the Pakistani dataset is the FYP's primary dataset (real users, real
prices, verified). The global 515K dataset is where BERT training happens and
proves the system works on real-world scale data. The old 40K global dataset
(no names, no reviews, no prices) was deleted.

---

## Dataset C — Considered but not used: HotelRec

This dataset was researched and evaluated for the project, then not adopted.

**Research paper:** "HotelRec: A Novel Very Large-Scale Hotel Recommendation Dataset"

**Reference:** Antognini, D., & Faltings, B. (2020). HotelRec: A Novel Very
Large-Scale Hotel Recommendation Dataset. In *Proceedings of the Twelfth
Language Resources and Evaluation Conference (LREC 2020)*, Marseille, France.
European Language Resources Association. ACL Anthology: 2020.lrec-1.605.
Dataset: https://github.com/Diego999/HotelRec

**What it contains:** 50,264,531 TripAdvisor hotel reviews (Feb 2001 – May 2019),
each with review text, an overall rating, and reviewer sub-ratings (cleanliness,
service, location, value, rooms, sleep quality) where provided.

**Why it was not used (the gap found):** HotelRec contains reviews only, keyed
to a TripAdvisor hotel URL. It has no hotel catalogue — no ready list of hotel
names, cities, prices, coordinates, or amenities — so by itself it cannot power
this project's hotel search and recommendation features, which need a catalogue
first and reviews second. Its reviews also end in 2019, and its size (50M
records) is far beyond FYP scope. The dataset was downloaded and inspected
during this evaluation (`Full_HotelRec.zip`, 14,383,775,451 bytes) before the
decision was made.

**Decision:** Datasets A and B above were retained: the self-collected Pakistani
dataset provides the real hotel catalogue, and the 515K Booking.com dataset
provides trainable review text at a manageable scale.
