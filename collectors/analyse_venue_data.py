
import json
from collections import Counter
from pathlib import Path

SOURCE = Path("data/venue_discovery/ukcinemas_directory_raw.json")
OUTPUT = Path("data/reports/venue_discovery_analysis.json")

def main():
    if not SOURCE.exists():
        raise FileNotFoundError(f"Missing input: {SOURCE}")

    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    records = data.get("records", [])

    countries = Counter()
    statuses = Counter()
    names = Counter()

    missing = Counter()
    duplicate_groups = {}

    for record in records:
        country = record.get("country") or "Unknown"
        status = record.get("source_status") or "Unknown"
        name = record.get("venue_name") or "Unknown"

        countries[country] += 1
        statuses[status] += 1

        key = (
            name.strip().lower(),
            (record.get("town") or "").strip().lower(),
            (record.get("address") or "").strip().lower()
        )
        names[key] += 1

        for field in [
            "address",
            "screen_count",
            "seat_capacity",
            "website"
        ]:
            if not record.get(field):
                missing[field] += 1

    for key, count in names.items():
        if count > 1:
            duplicate_groups[" | ".join(key)] = count

    report = {
        "source": data.get("source"),
        "collected_at": data.get("collected_at"),
        "total_records": len(records),
        "records_by_country": dict(countries),
        "records_by_reported_status": dict(statuses),
        "duplicate_groups": duplicate_groups,
        "duplicate_group_count": len(duplicate_groups),
        "missing_fields": dict(missing)
    }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print("=" * 45)
    print("VENUE DATA ANALYSIS")
    print("=" * 45)
    print(f"Total records: {len(records)}")
    print(f"Duplicate groups: {len(duplicate_groups)}")
    print("\nRecords by country:")
    for country, count in countries.most_common():
        print(f"{country}: {count}")

    print("\nReported statuses:")
    for status, count in statuses.most_common():
        print(f"{status}: {count}")

    print("\nMissing fields:")
    for field, count in missing.items():
        print(f"{field}: {count}")

    print(f"\nReport saved: {OUTPUT}")

if __name__ == "__main__":
    main()
