"""
Consolidate all scraped city JSON files into one master dealer table.

What it does:
  1. Reads every raw_dealer_pages/*.json file
  2. Merges all dealerList entries, de-duplicating by dealer id
     (a dealer could theoretically appear on more than one page/city)
  3. Extracts a "slug" from each dealer's homepage URL (the part after
     home.mobile.de/) — this is what we sort by before assigning IDs
  4. Assigns Händler IDs C0000001, C0000002, ... in slug-sorted order,
     so IDs stay stable if you ever re-run this later
  5. Flags obvious test accounts (mobile.de's own internal ones) so you
     can decide whether to drop them
  6. Writes dealers_combined.csv and prints a summary report

Run this from the same folder as scrape_dealers.py, after the full
(non-test) scrape has finished:

    python consolidate_dealers.py
"""

import json
import csv
from pathlib import Path
from urllib.parse import urlparse

RAW_DIR = Path("raw_dealer_pages")
OUTPUT_CSV = Path("dealers_combined.csv")

# Known test/dummy accounts to flag (add more here if you spot others)
TEST_ACCOUNT_MARKERS = ["testaccount", "test account", "- test"]


def extract_slug(homepage_url: str) -> str:
    """Pull the dealer slug out of a home.mobile.de URL, e.g.
    'https://home.mobile.de/CITYCARCOLONIA' -> 'CITYCARCOLONIA'
    """
    if not homepage_url:
        return ""
    path = urlparse(homepage_url).path
    return path.strip("/")


def is_test_account(name: str) -> bool:
    lower = name.lower()
    return any(marker in lower for marker in TEST_ACCOUNT_MARKERS)


def main():
    files = sorted(RAW_DIR.glob("*.json"))
    if not files:
        print(f"No JSON files found in {RAW_DIR.resolve()} — did the scrape run here?")
        return

    print(f"Reading {len(files)} files from {RAW_DIR}...\n")

    dealers_by_id = {}   # id -> dealer dict (deduped)
    per_city_counts = {}
    missing_homepage = 0
    no_description = 0
    test_accounts_found = []

    for f in files:
        # filename looks like "köln_0.json" -> city = "köln"
        city_from_filename = f.stem.rsplit("_", 1)[0]

        data = json.loads(f.read_text())
        dealer_list = data.get("dealerList", [])
        per_city_counts[city_from_filename] = per_city_counts.get(city_from_filename, 0) + len(dealer_list)

        for d in dealer_list:
            dealer_id = d.get("id")
            if not dealer_id:
                continue

            if dealer_id not in dealers_by_id:
                homepage_url = d.get("homepage", {}).get("url", "")
                if not homepage_url:
                    missing_homepage += 1
                if "description" not in d:
                    no_description += 1

                name = d.get("name", "")
                if is_test_account(name):
                    test_accounts_found.append((dealer_id, name))

                dealers_by_id[dealer_id] = {
                    "id": dealer_id,
                    "name": name,
                    "street": d.get("address", {}).get("street", ""),
                    "zipcode": d.get("address", {}).get("zipcode", ""),
                    "city": d.get("address", {}).get("city", ""),
                    "homepage_url": homepage_url,
                    "slug": extract_slug(homepage_url),
                    "description": d.get("description", ""),
                    "source_city_page": city_from_filename,
                }

    # Sort by slug, then assign sequential Händler IDs
    all_dealers = sorted(dealers_by_id.values(), key=lambda x: x["slug"].lower())
    for i, dealer in enumerate(all_dealers, start=1):
        dealer["haendler_id"] = f"C{i:07d}"

    # Write CSV
    fieldnames = [
        "haendler_id", "name", "street", "zipcode", "city",
        "homepage_url", "slug", "description", "source_city_page", "id",
    ]
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for dealer in all_dealers:
            writer.writerow(dealer)

    # ---- Report ----
    print("=== Per-city raw counts (before dedup) ===")
    for city, count in sorted(per_city_counts.items()):
        print(f"  {city}: {count}")

    print(f"\n=== Summary ===")
    print(f"Total raw dealer entries : {sum(per_city_counts.values())}")
    print(f"Unique dealers (deduped) : {len(all_dealers)}")
    print(f"Missing homepage URL     : {missing_homepage}")
    print(f"Missing description      : {no_description} (this is normal, not an error)")

    if test_accounts_found:
        print(f"\n=== Possible test accounts found ({len(test_accounts_found)}) — review before dropping ===")
        for tid, tname in test_accounts_found:
            print(f"  {tid}: {tname}")
    else:
        print("\nNo test accounts detected.")

    print(f"\nSaved: {OUTPUT_CSV.resolve()}")


if __name__ == "__main__":
    main()