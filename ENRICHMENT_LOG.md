# Price/Rating Enrichment Log — 2026-10-20

Real published rates collected from the web (Google Hotels listings, Trip.com, Agoda, hotel official site) for Lahore & Bahawalpur hotels. Only previously-empty fields were filled; existing verified snapshots untouched. Snapshot: check-in 2026-11-20, 1 night.

- GPL-008 | Pearl Continental Hotel Lahore (Lahore): price=Rs 35,953 (Google Hotels listing (web))
- LHR-084 | Pearl Continental Hotel (Lahore): price=Rs 35,953 (Google Hotels listing (web)); rating=4.6 (Google); reviews=45,000
- GPL-010 | Faletti's Hotel Lahore (Lahore): price=Rs 40,250 (Google Hotels listing (web))
- LHR-025 | Faletti's Hotel (Lahore): price=Rs 40,250 (Google Hotels listing (web)); rating=4.6 (Google); reviews=2,600
- LHR-044 | Hotel Falettis (Lahore): price=Rs 40,250 (Google Hotels listing (web)); rating=4.6 (Google); reviews=2,600
- GPB-007 | Faletti's Grand Bahawalpur (Bahawalpur): price=Rs 12,585 (Trip.com)
- GPL-009 | Avari Hotel Lahore (Lahore): price=Rs 29,250 (Google Hotels listing (web))
- LHR-011 | Avari Hotel (Lahore): price=Rs 29,250 (Google Hotels listing (web)); rating=4.5 (Google); reviews=16,000
- GPL-011 | The Nishat Hotel Johar Town (Lahore): price=Rs 44,584 (Trip.com)
- LHR-106 | Sunfort Hotel (Lahore): price=Rs 8,500 (Agoda); rating=4.0 (Agoda); reviews=592
- GPL-007 | Lahore Continental Hotel (Lahore): price=Rs 4,876 (Google Hotels listing (web)); rating=3.7 (Google); reviews=740
- LHR-081 | Park Lane Hotel (Lahore): price=Rs 7,000 (Google Hotels listing (web)); rating=4.4 (Google)
- GPL-012 | Nine Tree Luxury Hotel & Suites Lahore (Lahore): price=Rs 18,500 (Hotel official website); rating=4.3 (momondo (8.6/10)); reviews=1,091
- LHR-039 | Heritage Luxury Suites (Lahore): rating=4.5 (TripAdvisor); reviews=189
- LHR-028 | Four Points by Sheraton (Lahore): price=Rs 22,667 (Trip.com); rating=4.7 (Google)
- BWP-012 | Pak Continental Hotel (Bahawalpur): price=Rs 4,860 (Google Hotels (browser collection, 2026-10-16 snapshot of same property))

Notes: Grand Millennium Lahore is not a dataset row (skipped). Nishat Gulberg: no PKR rate published (USD only) — left unknown. Small Bahawalpur motels have no online bookable presence — left unknown.


## Round 2 — Google Hotels Bahawalpur list (2026-10-20, rates for 2–3 Nov)

- BWP-005 | Lataska: price=Rs 11,499; rating=4.6; reviews=108
- BWP-008 | Asia Hotel & Restaurant: rating=3.7; reviews=46
- BWP-010 | Pakistan Hotel: rating=3.6; reviews=124
- BWP-012 | Pak Continental Hotel: reviews=1,075
- BWP-014 | New Premier Hotel: rating=4.0; reviews=722
- GPB-001 | Hotel Star View Bahawalpur: rating=3.8; reviews=133
- GPB-003 | Lataska Hotel Bahawalpur: price=Rs 11,499; rating=4.6; reviews=108
- GPB-004 | Niagara Falls Bahawalpur: price=Rs 7,500; rating=4.2; reviews=73
- GPB-007 | Faletti's Grand Bahawalpur: rating=4.1; reviews=342
- GPB-008 | New Premier Hotel Bahawalpur: rating=4.0; reviews=722


## Round 3 — Google Hotels Lahore list (2026-10-20, rates for 2–3 Nov)

76 hotels extracted from Google Hotels; 33 dataset rows matched unambiguously and updated. Ambiguous fuzzy matches (Grand Hotel, Avari Xpress, Faletti’s Express/MM Alam, Royal Fort, Metro, Family Ties) were rejected. Rows filled earlier the same day from weaker snippet sources were replaced with the consistent Google Hotels snapshot (mode=repl); original 2026-10-16 snapshots were never overwritten.

- LHR-070 | Luxus Grand Hotel (fill): price=Rs 14,008; rating=4.4; reviews=6,690
- GPL-001 | Luxus Grand Hotel Lahore (fill): price=Rs 14,008
- LHR-110 | The Nishat Hotel (fill): price=Rs 36,626; rating=4.5; reviews=18,474
- LHR-080 | Panoramic Hotel Lahore (fill): price=Rs 5,746; rating=4.4; reviews=1,021
- GPL-007 | Lahore Continental Hotel (repl): price=Rs 12,650; rating=4.2; reviews=1,624
- LHR-082 | Park View Hotel (fill): price=Rs 4,997; rating=4.1; reviews=838
- LHR-016 | Chancery (fill): price=Rs 4,243; rating=3.8; reviews=211
- LHR-021 | Crown Hotel (fill): price=Rs 4,560; rating=4.4; reviews=608
- GPL-004 | Park Lane Hotel Lahore (fill): price=Rs 18,243
- LHR-081 | Park Lane Hotel (repl): price=Rs 18,243; rating=4.2; reviews=7,014
- LHR-098 | Saffron D'or Hotel (fill): price=Rs 8,986; rating=3.9; reviews=313
- GPL-013 | Ramada by Wyndham Lahore Gulberg II (fill): price=Rs 34,304; rating=4.4; reviews=60
- LHR-025 | Faletti's Hotel (repl): price=Rs 24,962; rating=4.3; reviews=16,072
- LHR-044 | Hotel Falettis (repl): price=Rs 24,962; rating=4.3; reviews=16,072
- GPL-010 | Faletti's Hotel Lahore (repl): price=Rs 24,962; reviews=16,072
- LHR-037 | Heaven Hotel (fill): price=Rs 12,000; rating=4.0; reviews=1,479
- LHR-066 | Lawrence view Hotel (fill): price=Rs 7,763; rating=4.5; reviews=1,092
- GPL-020 | Hotel One Garden Town Lahore (fill): price=Rs 14,878; rating=4.2; reviews=1,016
- LHR-039 | Heritage Luxury Suites (repl): price=Rs 24,732; reviews=929
- GPL-003 | Heritage Luxury Suites Lahore (fill): price=Rs 24,732
- LHR-047 | Hotel Marcopolo (fill): price=Rs 8,200; rating=3.9; reviews=2,174
- LHR-028 | Four Points by Sheraton (repl): price=Rs 29,852; rating=4.3; reviews=8,171
- LHR-058 | Indus Hotel (fill): price=Rs 11,000; rating=4.0; reviews=412
- GPL-014 | Best Western Premier Hotel Gulberg Lahore (fill): price=Rs 25,959; rating=4.2; reviews=1,104
- LHR-057 | Hotel Tulip Inn (fill): price=Rs 2,971; rating=3.5; reviews=1,530
- GPL-002 | Hotel One The Mall Lahore (fill): price=Rs 14,298
- LHR-084 | Pearl Continental Hotel (repl): price=Rs 31,856; rating=4.4; reviews=45,644
- GPL-008 | Pearl Continental Hotel Lahore (repl): price=Rs 31,856; reviews=45,644
- LHR-011 | Avari Hotel (repl): price=Rs 27,088; rating=4.8; reviews=43,460
- GPL-009 | Avari Hotel Lahore (repl): price=Rs 27,088; reviews=43,460
- LHR-018 | City View Hotel (fill): price=Rs 3,250; rating=3.7; reviews=239
- LHR-056 | Hotel Tourist Inn Lahore (fill): price=Rs 5,419; rating=4.1; reviews=1,255
- GPL-006 | The Nishat Hotel Gulberg Lahore (fill): price=Rs 36,626
