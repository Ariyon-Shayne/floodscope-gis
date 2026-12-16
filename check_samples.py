"""Inspect the exported dataset before committing to a study event."""

import argparse
import csv
import math
from collections import Counter, defaultdict
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", type=Path, nargs="?",
                        default=Path("data/raw/flood_samples.csv"))
    args = parser.parse_args()
    if not args.csv_path.is_file():
        parser.exit(1, f"Missing Earth Engine export: {args.csv_path}\n")

    counts = Counter()
    blocks = defaultdict(set)
    seen = set()
    rejected = 0
    with args.csv_path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.DictReader(source)
        required = {"event_id", "longitude", "latitude", "elevation_m",
                    "slope_deg", "flooded"}
        missing = required.difference(rows.fieldnames or [])
        if missing:
            parser.exit(1, f"Missing columns: {', '.join(sorted(missing))}\n")
        for row in rows:
            try:
                lat = float(row["latitude"])
                lon = float(row["longitude"])
                label = float(row["flooded"])
                event = row["event_id"].strip()
                if not (event and -90 <= lat <= 90 and -180 <= lon <= 180
                        and label in (0, 1)):
                    raise ValueError
            except (AttributeError, TypeError, ValueError):
                rejected += 1
                continue
            key = (event, lat, lon)
            if key in seen:
                rejected += 1
                continue
            seen.add(key)
            counts[int(label)] += 1
            blocks[int(label)].add((math.floor(lat * 10), math.floor(lon * 10)))

    for label in (0, 1):
        print(f"Class {label}: {counts[label]} samples across {len(blocks[label])} spatial blocks")
    print(f"Invalid or duplicate rows: {rejected}")
    if any(len(blocks[label]) < 2 for label in (0, 1)):
        parser.exit(1, "Each class needs at least two spatial blocks for a holdout.\n")


if __name__ == "__main__":
    main()
