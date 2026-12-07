#!/usr/bin/env python3
"""
Preprocessing script — Intelligent Hotel Assistant (FYP), Notebook 04.

Raw batches (hotels_master.csv + hotels_google_places.csv)
  -> hotels_processed.csv + preprocessing_report.md

Rules (user-approved):
  - No fabricated data: unknowns stay NULL / "Unknown", never imputed.
  - Amenities keep 3 states: True / False / Unknown (never assume False).
  - Cross-batch exact duplicates: keep the richer Places API row.
"""
import csv, re, os
from collections import Counter

RAW_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       '..', 'data', 'new_hotel_dataset')
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       '..', 'data', 'processed')
os.makedirs(OUT_DIR, exist_ok=True)

AMENITY_COLS = ['swimming_pool', 'restaurant', 'breakfast_available',
                'wifi_available', 'parking_available', 'air_conditioning',
                'gym_available', 'room_service', 'laundry_service',
                'family_friendly', 'conference_facilities', 'airport_shuttle',
                'wheelchair_accessibility', 'pet_friendly', 'smoking_policy']

KEPT_COLS = (['hotel_id', 'hotel_name', 'hotel_type', 'city', 'full_address',
              'latitude', 'longitude', 'google_maps_url', 'hotel_description',
              'room_types', 'booking_url', 'overall_rating', 'rating_scale',
              'total_review_count', 'source_platform']
             + AMENITY_COLS +
             ['source_name', 'source_url', 'source_type', 'date_collected',
              'verification_status', 'data_completeness'])

report = []


def clean_text(s):
    if s is None:
        return ''
    return re.sub(r'\s+', ' ', s.strip())


def to_float(s):
    try:
        return round(float(s), 2) if s not in (None, '') else ''
    except (ValueError, TypeError):
        return ''


def to_int(s):
    try:
        return int(float(s)) if s not in (None, '') else ''
    except (ValueError, TypeError):
        return ''


def main():
    master = list(csv.DictReader(
        open(os.path.join(RAW_DIR, 'hotels_master.csv'), encoding='utf-8')))
    places = list(csv.DictReader(
        open(os.path.join(RAW_DIR, 'hotels_google_places.csv'), encoding='utf-8')))
    report.append(f"Raw input: {len(master)} OSM rows + {len(places)} Places rows "
                  f"= {len(master) + len(places)} total")

    # 1. Normalise amenities: '' -> 'Unknown', validate 3-state values
    amenity_dist_before = Counter()
    for r in master + places:
        for c in AMENITY_COLS:
            v = (r.get(c) or '').strip()
            amenity_dist_before[v or '(empty)'] += 1
            r[c] = v if v in ('True', 'False') else 'Unknown'

    # 2. Clean text fields
    for r in master + places:
        for c in ['hotel_name', 'full_address', 'hotel_description',
                  'booking_url', 'room_types', 'google_maps_url']:
            r[c] = clean_text(r.get(c))

    # 3. Numeric normalisation (no imputation)
    for r in master + places:
        r['latitude'] = to_float(r['latitude'])
        r['longitude'] = to_float(r['longitude'])
        r['overall_rating'] = to_float(r['overall_rating'])
        r['total_review_count'] = to_int(r['total_review_count'])

    # 4. Cross-batch dedup: exact (name, city) match -> keep Places row
    def key(r):
        return (r['hotel_name'].lower(), r['city'].lower())
    place_keys = {key(r) for r in places if r['hotel_name']}
    dropped = [r['hotel_id'] for r in master
               if r['hotel_name'] and key(r) in place_keys]
    master = [r for r in master if r['hotel_id'] not in set(dropped)]
    report.append(f"Cross-batch exact duplicates removed (kept richer Places "
                  f"row): {len(dropped)} -> {', '.join(sorted(dropped))}")

    rows = master + places

    # 5. Recompute data_completeness on kept columns (honest, post-cleaning)
    score_cols = [c for c in KEPT_COLS
                  if c not in ('hotel_id', 'source_name', 'source_url',
                               'source_type', 'date_collected',
                               'verification_status', 'data_completeness')]
    for r in rows:
        filled = sum(1 for c in score_cols
                     if r.get(c) not in (None, '')
                     and not (c in AMENITY_COLS and r.get(c) == 'Unknown'))
        r['data_completeness'] = round(filled / len(score_cols), 3)

    # 6. Write processed CSV (kept columns only)
    out_csv = os.path.join(OUT_DIR, 'hotels_processed.csv')
    with open(out_csv, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=KEPT_COLS)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, '') for c in KEPT_COLS})

    # 7. Report
    report.append(f"Processed output: {len(rows)} unique hotels -> {out_csv}")
    report.append(f"Columns kept: {len(KEPT_COLS)} of 73 "
                  f"(100%-null placeholders dropped, raw files untouched)")
    amen_cov = dict(Counter(r['restaurant'] for r in rows))
    report.append(f"Amenity coverage (restaurant col): {amen_cov}")
    report.append(f"Rows with rating: "
                  f"{sum(1 for r in rows if r['overall_rating'] != '')}")
    report.append(f"Rows with price: "
                  f"{sum(1 for r in rows if r.get('price_per_night'))} "
                  f"(prices arrive in Batch 4, not invented)")
    report.append(f"City distribution: {dict(Counter(r['city'] for r in rows))}")

    with open(os.path.join(OUT_DIR, 'preprocessing_report.md'), 'w',
              encoding='utf-8') as f:
        f.write('# Preprocessing Report — Notebook 04\n\n')
        for line in report:
            f.write(f'- {line}\n')

    print('\n'.join(report))
    print(f'\nDone. Files in {OUT_DIR}')


if __name__ == '__main__':
    main()
