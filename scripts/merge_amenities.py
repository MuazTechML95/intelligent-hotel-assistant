#!/usr/bin/env python3
"""
Gap 2 - Amenity data merge script.

Validates a hand-filled amenities CSV (from data/amenities/*_template.csv)
and merges it into data/hotels_processed.csv.

Rules (data-honesty):
  - Amenity values in the filled file: Yes / No / Unknown.
    Yes -> stored as 'True', No -> stored as 'False', Unknown -> untouched.
  - A row that claims any Yes/No value AND is marked verification_status
    'verified' MUST have source_url and date_checked (YYYY-MM-DD).
  - Provenance is written per hotel into three columns on hotels_processed.csv:
    amenities_source_url, amenities_date_checked, amenities_verification_status
    (created automatically if missing).
  - The original hotels file is backed up before any write (not in --dry-run).
  - If ANY validation error exists, nothing is written and exit code is 1.

Usage:
  python scripts/merge_amenities.py --input data/amenities/bahawalpur_amenities_filled.csv
  python scripts/merge_amenities.py --input <file> --hotels data/hotels_processed.csv --dry-run
"""
import argparse
import csv
import re
import shutil
import sys
from datetime import datetime

AMENITY_COLUMNS = [
    "swimming_pool",
    "restaurant",
    "breakfast_available",
    "wifi_available",
    "parking_available",
    "gym_available",
]
REQUIRED_COLUMNS = ["hotel_id", "hotel_name"] + AMENITY_COLUMNS + [
    "source_url",
    "date_checked",
    "verification_status",
]
PROVENANCE_COLUMNS = [
    "amenities_source_url",
    "amenities_date_checked",
    "amenities_verification_status",
]
YES = {"yes", "true", "1", "y"}
NO = {"no", "false", "0", "n"}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def norm_value(raw):
    """Return 'True', 'False', or None (None = no claim / leave untouched)."""
    v = (raw or "").strip().lower()
    if v in YES:
        return "True"
    if v in NO:
        return "False"
    if v in ("unknown", ""):
        return None
    return "INVALID:" + (raw or "")


def main():
    ap = argparse.ArgumentParser(description="Validate + merge a filled amenities CSV.")
    ap.add_argument("--input", required=True, help="Filled amenities CSV")
    ap.add_argument("--hotels", default="data/hotels_processed.csv",
                    help="Hotels CSV to merge into (default: data/hotels_processed.csv)")
    ap.add_argument("--dry-run", action="store_true",
                    help="Validate and report only; write nothing")
    args = ap.parse_args()

    # ---- load hotels -------------------------------------------------------
    with open(args.hotels, newline="", encoding="utf-8") as f:
        hotels = list(csv.DictReader(f))
        hotel_fields = list(hotels[0].keys()) if hotels else []
    hotel_by_id = {r["hotel_id"]: r for r in hotels}

    # ---- load filled file --------------------------------------------------
    with open(args.input, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        filled = list(reader)
        filled_fields = reader.fieldnames or []

    errors = []
    missing = [c for c in REQUIRED_COLUMNS if c not in filled_fields]
    if missing:
        errors.append(f"Missing columns in input: {missing}")

    seen_ids = set()
    updates = {}  # hotel_id -> {amenity_col: 'True'/'False'}
    provenance = {}  # hotel_id -> (source_url, date_checked, status)
    skipped_rows = 0

    for i, row in enumerate(filled, start=2):  # line 1 = header
        hid = (row.get("hotel_id") or "").strip()
        if not hid:
            errors.append(f"Line {i}: empty hotel_id")
            continue
        if hid in seen_ids:
            errors.append(f"Line {i}: duplicate hotel_id {hid}")
            continue
        seen_ids.add(hid)
        if hid not in hotel_by_id:
            errors.append(f"Line {i}: hotel_id {hid} not found in {args.hotels}")
            continue

        status = (row.get("verification_status") or "").strip().lower()
        if status not in ("verified", "unverified"):
            errors.append(f"Line {i} ({hid}): verification_status must be "
                          f"'verified' or 'unverified', got '{status}'")
            continue

        claims = {}
        bad = False
        for col in AMENITY_COLUMNS:
            v = norm_value(row.get(col))
            if isinstance(v, str) and v.startswith("INVALID:"):
                errors.append(f"Line {i} ({hid}): {col} value '{row.get(col)}' "
                              f"is not Yes / No / Unknown")
                bad = True
            elif v is not None:
                claims[col] = v
        if bad:
            continue

        if not claims:
            skipped_rows += 1
            continue

        if status == "verified":
            src = (row.get("source_url") or "").strip()
            date = (row.get("date_checked") or "").strip()
            if not src:
                errors.append(f"Line {i} ({hid}): verified row needs source_url")
                continue
            if not DATE_RE.match(date):
                errors.append(f"Line {i} ({hid}): date_checked must be YYYY-MM-DD, "
                              f"got '{date}'")
                continue

        updates[hid] = claims
        provenance[hid] = (
            (row.get("source_url") or "").strip(),
            (row.get("date_checked") or "").strip(),
            status,
        )

    # ---- report ------------------------------------------------------------
    print(f"Input rows:            {len(filled)}")
    print(f"Hotels to update:      {len(updates)}")
    print(f"Rows skipped (all Unknown): {skipped_rows}")
    per_col = {c: 0 for c in AMENITY_COLUMNS}
    for claims in updates.values():
        for c in claims:
            per_col[c] += 1
    for c, n in per_col.items():
        if n:
            print(f"  {c}: {n} value(s)")

    if errors:
        print(f"\nVALIDATION FAILED - {len(errors)} error(s), nothing written:")
        for e in errors:
            print("  -", e)
        return 1

    if args.dry_run:
        print("\nDRY RUN - validation passed, no file written.")
        return 0

    if not updates:
        print("\nNothing to merge (no Yes/No claims). File unchanged.")
        return 0

    # ---- merge + write ------------------------------------------------------
    for col in PROVENANCE_COLUMNS:
        if col not in hotel_fields:
            hotel_fields.append(col)
            for r in hotels:
                r[col] = ""

    for hid, claims in updates.items():
        hotel_by_id[hid].update(claims)
        src, date, status = provenance[hid]
        hotel_by_id[hid]["amenities_source_url"] = src
        hotel_by_id[hid]["amenities_date_checked"] = date
        hotel_by_id[hid]["amenities_verification_status"] = status

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = f"{args.hotels}.bak-{stamp}"
    shutil.copy2(args.hotels, backup)
    with open(args.hotels, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=hotel_fields)
        w.writeheader()
        w.writerows(hotels)

    print(f"\nMERGED OK -> {args.hotels}")
    print(f"Backup of original: {backup}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
