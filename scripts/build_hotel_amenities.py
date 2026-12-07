#!/usr/bin/env python3
"""
Gap 3 - Build the normalized hotel_amenities table (CSV form).

Reads data/hotels_processed.csv and writes data/hotel_amenities.csv with one
row per (hotel, amenity): hotel_id, amenity, value, source_url, date_checked,
verification_status. Provenance comes from the amenities_* columns that
scripts/merge_amenities.py maintains; hotels never amenity-checked get blank
provenance. This CSV is the import source for the hotel_amenities table in
database/schema.sql.

Usage: python scripts/build_hotel_amenities.py
"""
import csv
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
AMENITIES = ["swimming_pool", "restaurant", "breakfast_available",
             "wifi_available", "parking_available", "gym_available"]


def main():
    src = ROOT / "data" / "hotels_processed.csv"
    dst = ROOT / "data" / "hotel_amenities.csv"
    with open(src, newline="", encoding="utf-8") as f:
        hotels = list(csv.DictReader(f))
    rows = []
    for h in hotels:
        for a in AMENITIES:
            rows.append({
                "hotel_id": h["hotel_id"],
                "amenity": a,
                "value": (h.get(a) or "Unknown").strip() or "Unknown",
                "source_url": h.get("amenities_source_url", ""),
                "date_checked": h.get("amenities_date_checked", ""),
                "verification_status": h.get(
                    "amenities_verification_status", ""),
            })
    with open(dst, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    known = sum(1 for r in rows if r["value"] != "Unknown")
    print(f"{dst}: {len(rows)} rows ({len(hotels)} hotels x {len(AMENITIES)} "
          f"amenities), {known} with a known value")


if __name__ == "__main__":
    main()
