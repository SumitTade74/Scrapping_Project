"""
Consolidate the full NRW dealer directory into one master table.
----------------------------------------------------------------------
Reads every raw_dealer_pages/nrw_*.json file, merges and deduplicates
by dealer id, filters out dealers that aren't actually in NRW despite
appearing in the directory, and assigns Händler IDs (C0000001+).

WHY POSTCODE ALONE DOESN'T WORK:
Early recon found dealers in Rimini (Italy), Kaunas (Lithuania), and
Stráž nad Nisou (Czech Republic) listed in the NRW directory — and
their postal codes (47922, 46354, 46303) coincidentally fall inside
normal-looking NRW postcode ranges, purely by numeric coincidence
(postcodes are country-specific; a 5-digit Lithuanian code has no
relationship to German geography). A postcode-range filter would have
let all three through.

WHAT THIS USES INSTEAD — multiple independent signals:
  1. Known-city whitelist: every page's JSON includes a "dealerInArea"
     and "topCities" list — mobile.de's own list of ~185 real NRW
     cities. Used as a positive signal, not a strict filter (NRW has
     ~400 municipalities total, so many genuine small-town dealers
     won't appear on this "top cities" list — excluding them outright
     would incorrectly remove real NRW dealers).
  2. Street address pattern: German streets almost always end in a
     suffix (straße/weg/allee/platz/ring/...). Non-German streets
     often start with a language-specific word instead (Via/Rue/Calle/
     ulica/...) — a strong signal when present.
  3. Company legal suffix: foreign entity types (srl, s.r.o., UAB,
     SIA, OÜ, Sp. z o.o., ...) are unambiguous — no German business
     uses these.

A dealer is only EXCLUDED if a clear foreign signal is present (#2 or
#3). A dealer with a city not on the whitelist but no other red flag
is KEPT and logged as "uncertain_city" — flagged for transparency in
the report, not silently dropped.

Run after the full scrape_dealers.py run has completed:
    python consolidate_dealers.py
"""

import json
import csv
import re
from pathlib import Path
from urllib.parse import urlparse

RAW_DIR = Path("raw_dealer_pages")
OUTPUT_CSV = Path("dealers_combined.csv")
EXCLUDED_CSV = Path("dealers_excluded.csv")
FLAGGED_CSV = Path("dealers_flagged_uncertain.csv")

TEST_ACCOUNT_MARKERS = ["testaccount", "test account", "- test"]

GERMAN_STREET_SUFFIXES = [
    "straße", "strasse", "str.", "str ", "weg", "allee", "platz", "ring",
    "damm", "gasse", "ufer", "chaussee", "steig", "pfad", "hof", "markt",
    "promenade", "berg", "tal",
]
FOREIGN_STREET_PREFIXES = [
    "via ", "rue ", "calle ", "ulica ", "ulice ", "cesta ", "gatvė",
    "rua ", "strada ", "avenida ", "avenue ",
]
FOREIGN_COMPANY_SUFFIXES = [
    "srl", "s.r.o.", "sro", "uab", "sia", "oü", "sp. z o.o.",
    "sp.z o.o.", "sas", "sarl", "kft", "d.o.o.", "doo",
]


def load_known_nrw_cities(sample_file: Path) -> set:
    data = json.loads(sample_file.read_text())
    cities = set()
    for section in ("topCities", "dealerInArea"):
        for entry in data.get(section, {}).get("list", []) or []:
            label = entry.get("label", "").strip().lower()
            if label:
                cities.add(label)
    return cities


def looks_foreign(street: str, name: str):
    street_lower = (street or "").lower()
    name_lower = (name or "").lower()

    for prefix in FOREIGN_STREET_PREFIXES:
        if street_lower.startswith(prefix):
            return f"foreign_street_prefix:{prefix.strip()}"

    for suffix in FOREIGN_COMPANY_SUFFIXES:
        if re.search(rf"\b{re.escape(suffix.strip())}\b", name_lower):
            return f"foreign_company_suffix:{suffix.strip()}"

    return None


def extract_slug(homepage_url: str) -> str:
    if not homepage_url:
        return ""
    return urlparse(homepage_url).path.strip("/")


def is_test_account(name: str) -> bool:
    lower = name.lower()
    return any(marker in lower for marker in TEST_ACCOUNT_MARKERS)


def main():
    files = sorted(RAW_DIR.glob("nrw_*.json"))
    if not files:
        print(f"No nrw_*.json files found in {RAW_DIR.resolve()} — "
              f"did the full scrape_dealers.py run complete?")
        return

    print(f"Reading {len(files)} pages from {RAW_DIR}...\n")

    known_cities = load_known_nrw_cities(files[0])
    print(f"Loaded {len(known_cities)} known NRW city names from mobile.de's own reference list\n")

    dealers_by_id = {}
    total_raw = 0

    for f in files:
        data = json.loads(f.read_text())
        dealer_list = data.get("dealerList", [])
        total_raw += len(dealer_list)
        for d in dealer_list:
            dealer_id = d.get("id")
            if dealer_id and dealer_id not in dealers_by_id:
                dealers_by_id[dealer_id] = d

    print(f"Total raw entries      : {total_raw}")
    print(f"Unique dealers (deduped): {len(dealers_by_id)}\n")

    kept = []
    excluded = []
    flagged_uncertain = []
    test_accounts = []

    for dealer_id, d in dealers_by_id.items():
        name = d.get("name", "")
        address = d.get("address", {})
        city = address.get("city", "")
        street = address.get("street", "")
        zipcode = address.get("zipcode", "")
        homepage_url = d.get("homepage", {}).get("url", "")
        slug = extract_slug(homepage_url)

        if is_test_account(name):
            test_accounts.append((dealer_id, name))
            continue

        foreign_reason = looks_foreign(street, name)
        if foreign_reason:
            excluded.append({
                "id": dealer_id, "name": name, "city": city,
                "street": street, "zipcode": zipcode, "reason": foreign_reason,
            })
            continue

        city_known = city.strip().lower() in known_cities
        if not city_known:
            flagged_uncertain.append({
                "id": dealer_id, "name": name, "city": city,
                "street": street, "zipcode": zipcode,
            })

        kept.append({
            "id": dealer_id,
            "name": name,
            "street": street,
            "zipcode": zipcode,
            "city": city,
            "bundesland": "Nordrhein-Westfalen",
            "land": "Deutschland",
            "homepage_url": homepage_url,
            "slug": slug,
            "mobile_de_link": f"https://home.mobile.de/{slug}" if slug else "",
            "description": d.get("description", ""),
            "city_verified": "yes" if city_known else "unverified",
        })

    kept.sort(key=lambda x: x["slug"].lower())
    for i, dealer in enumerate(kept, start=1):
        dealer["haendler_id"] = f"C{i:07d}"

    fieldnames = [
        "haendler_id", "name", "street", "zipcode", "city", "bundesland",
        "land", "homepage_url", "slug", "mobile_de_link", "description",
        "city_verified", "id",
    ]
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(kept)

    if excluded:
        with open(EXCLUDED_CSV, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=["id", "name", "city", "street", "zipcode", "reason"])
            writer.writeheader()
            writer.writerows(excluded)

    if flagged_uncertain:
        with open(FLAGGED_CSV, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=["id", "name", "city", "street", "zipcode"])
            writer.writeheader()
            writer.writerows(flagged_uncertain)

    print("=== Summary ===")
    print(f"Kept (final dealer count)      : {len(kept)}")
    print(f"Excluded (clear foreign signal): {len(excluded)}  -> see {EXCLUDED_CSV}")
    print(f"Flagged uncertain city, kept   : {len(flagged_uncertain)}  -> see {FLAGGED_CSV}")
    print(f"Test accounts excluded         : {len(test_accounts)}")
    for tid, tname in test_accounts:
        print(f"    {tid}: {tname}")

    print(f"\nSaved: {OUTPUT_CSV.resolve()}")


if __name__ == "__main__":
    main()