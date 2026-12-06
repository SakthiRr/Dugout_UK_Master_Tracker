
import json
import re
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

SOURCE_URL = "https://ukcinemas.org/open"
OUTPUT_FILE = Path("data/venue_discovery/ukcinemas_directory_raw.json")

def clean(value):
    return " ".join(value.split()) if value else ""

def number(value):
    match = re.search(r"\d[\d,]*", value or "")
    return int(match.group().replace(",", "")) if match else None

def make_id(name, town, address):
    key = f"{name}|{town}|{address}".lower()
    return "UKCD-" + hashlib.sha1(key.encode()).hexdigest()[:12].upper()

def main():
    print("Fetching UK cinema directory...")

    response = requests.get(
        SOURCE_URL,
        headers={"User-Agent": "DugoutUKMasterTracker/1.0"},
        timeout=60
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    records = []

    for table in soup.find_all("table"):
        headers = [
            clean(cell.get_text(" ", strip=True)).lower()
            for cell in table.find_all("th")
        ]

        required = [
            "country", "town", "cinema", "address",
            "region", "status", "screens", "seats"
        ]

        if not all(header in headers for header in required):
            continue

        positions = {name: headers.index(name) for name in required}

        for row in table.find_all("tr"):
            cells = row.find_all(["td", "th"])
            if len(cells) < len(headers):
                continue

            values = [
                clean(cell.get_text(" ", strip=True))
                for cell in cells
            ]

            if values[positions["country"]].lower() == "country":
                continue

            name_cell = cells[positions["cinema"]]
            link = name_cell.find("a", href=True)

            name = values[positions["cinema"]]
            town = values[positions["town"]]
            address = values[positions["address"]]

            if not name or not town:
                continue

            records.append({
                "source_record_id": make_id(name, town, address),
                "venue_name": name,
                "town": town,
                "country": values[positions["country"]],
                "address": address,
                "region": values[positions["region"]],
                "source_status": values[positions["status"]],
                "screen_count": number(values[positions["screens"]]),
                "seat_capacity": number(values[positions["seats"]]),
                "website": urljoin(
                    SOURCE_URL, link["href"]
                ) if link else None,
                "source_id": "UKCD001",
                "source_url": SOURCE_URL
            })

        if records:
            break

    if not records:
        raise RuntimeError(
            "No cinema records found. Directory layout may have changed."
        )

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    result = {
        "source": "UK Cinemas Directory",
        "source_url": SOURCE_URL,
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "record_count": len(records),
        "records": records
    }

    OUTPUT_FILE.write_text(
        json.dumps(result, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print("=" * 45)
    print("VENUE DISCOVERY SUMMARY")
    print("=" * 45)
    print(f"Records collected: {len(records)}")
    print(f"Output: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
