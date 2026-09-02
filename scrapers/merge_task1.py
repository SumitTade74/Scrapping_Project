"""
Final merge script - Task 1 output tables
------------------------------------------
Combines dealers_combined.csv (directory data) with raw_dealer_contacts/*.json
(scraped phone/vehicle-count/About Us/vehicle listings) into the two tables
the PDF spec actually asks for:

    task1_vendors.csv   - one row per dealer
    task1_vehicles.csv  - one row per vehicle (deep-scraped dealers only)

HONEST FIELD COVERAGE (see RPA_Task_Coverage_Status.docx for the full
picture) - fields this script CANNOT populate, because nothing has
scraped them yet, are left blank rather than guessed:
    Vendor:  2. Telephone/MobilTelefon/Fax/Email only exist for
             deep-scraped dealers (About Us modal, ~450 of 6,888)
    Vehicle: Fahrzeugzustand, CO2-Emissionen, Sitzplaetze, Getriebe,
             Schadstoffklasse, Farbe, Baureihe, Ausstattungslinie,
             Hubraum, Tueren, Fahrzeughalter, and the entire Financing
             block all require the VIP per-car page scraper, which
             has not been built yet.
    Markes/Models are NOT yet split from the raw listing title - that
             parsing logic (Task 2 prep) hasn't been written either.
             This script outputs the raw title as-is in a 'title_raw'
             column so nothing is lost, but Markes/Models are blank.

DEDUP: the category-navigation bug found tonight caused some
deep-scraped dealers to have the same physical vehicle counted once
per category it (incorrectly) appeared under. This script dedupes on
(haendler_id, title, price_raw, first_registration, mileage_km) -
if all four match, it's treated as the same car and kept once.

USAGE:
    python merge_task1.py
"""

import csv
import json
import re
from pathlib import Path

DEALERS_CSV = Path("dealers_combined.csv")
CONTACTS_DIR = Path("raw_dealer_contacts")
VENDORS_OUT = Path("task1_vendors.csv")
VEHICLES_OUT = Path("task1_vehicles.csv")


def load_dealers():
    with open(DEALERS_CSV, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def load_contact_data():
    """Returns {haendler_id: parsed_json_dict} for every scraped dealer."""
    data = {}
    for fp in CONTACTS_DIR.glob("*.json"):
        try:
            parsed = json.loads(fp.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"  ! could not read {fp.name}: {e}")
            continue
        haendler_id = parsed.get("haendler_id") or fp.stem
        data[haendler_id] = parsed
    return data


def resolve_hauptseite(dealer_row: dict) -> str:
    """Only populate Hauptseite when homepage_url is a REAL external site,
    not a mobile.de link masquerading as one - confirmed 332 dealers in
    dealers_combined.csv have a genuine external homepage_url already."""
    url = dealer_row.get("homepage_url", "") or ""
    if url and "home.mobile.de" not in url:
        return url
    return ""


def resolve_mobile_de_link(dealer_row: dict, scraped: dict) -> str:
    """Prefer mobile_de_link column; fall back to homepage_url if THAT is
    the mobile.de link instead; fall back to the scraped 'url' field if
    the dealer was actually visited (covers the 112 recoverable-via-
    mobile_de_link dealers even though they weren't scraped this run)."""
    if dealer_row.get("mobile_de_link"):
        return dealer_row["mobile_de_link"]
    homepage = dealer_row.get("homepage_url", "") or ""
    if "home.mobile.de" in homepage:
        return homepage
    if scraped and scraped.get("url"):
        return scraped["url"]
    return ""


def build_vendor_row(dealer_row: dict, scraped: dict) -> dict:
    about_us = (scraped or {}).get("about_us") or {}
    return {
        "Haendler_ID": dealer_row.get("haendler_id", ""),
        "Haendlername": dealer_row.get("name", ""),
        "Standort": dealer_row.get("street", ""),
        "PLZ": dealer_row.get("zipcode", ""),
        "Staedte": dealer_row.get("city", ""),
        "Bundesland": dealer_row.get("bundesland", ""),
        "Land": dealer_row.get("land", ""),
        "Telephone_Number": (scraped or {}).get("telephone", "") or "",
        "2_Telephone_Number": about_us.get("secondary_phone", "") or "",
        "MobilTelefon": about_us.get("mobile_phone", "") or "",
        "Fax_Number": about_us.get("fax", "") or "",
        "Email_ID": about_us.get("email", "") or "",
        "Hauptseite": resolve_hauptseite(dealer_row),
        "Mobile_de_Links": resolve_mobile_de_link(dealer_row, scraped),
        "Anzahl_der_Fahrzeuge": (scraped or {}).get("vehicle_count", ""),
        # bookkeeping columns, not in the PDF spec, but useful for
        # honest reporting - not every dealer was scraped, and not
        # every scraped dealer was deep-scraped
        "_was_scraped": bool(scraped),
        "_was_deep_scraped": bool((scraped or {}).get("deep_scraped")),
    }


POWER_KW_PATTERN = re.compile(r"(\d+)")


def build_vehicle_rows(dealer_row: dict, scraped: dict) -> list:
    if not scraped or not scraped.get("deep_scraped"):
        return []

    haendler_id = dealer_row.get("haendler_id", "")
    haendlername = dealer_row.get("name", "")
    plz = dealer_row.get("zipcode", "")

    rows = []
    for v in scraped.get("vehicles", []):
        leistung = ""
        if v.get("power_kw"):
            leistung = f"{v['power_kw']} kW"
            if v.get("power_hp"):
                leistung += f" ({v['power_hp']} PS)"

        rows.append({
            "Haendler_ID": haendler_id,
            "Haendlername": haendlername,
            "PLZ": plz,
            "Markes": "",  # not yet split from title - see module docstring
            "Models": "",  # not yet split from title - see module docstring
            "title_raw": v.get("title", ""),
            "Fahrzeugtyp": v.get("category_label", ""),
            "Fahrzeugzustand": "",  # VIP page only - not scraped yet
            "Erstzulassung": v.get("first_registration", "") or "",
            "Kilometerstand": v.get("mileage_km", "") or "",
            "Kraftstoffart": v.get("fuel_type", "") or "",
            "CO2_Emissionen": "",       # VIP page only
            "Preis": v.get("price_raw", "") or "",
            "Leistung": leistung,
            "Anzahl_Sitzplaetze": "",   # VIP page only
            "Getriebe": "",             # VIP page only
            "Schadstoffklasse": "",     # VIP page only
            "Farbe": "",                # VIP page only
            "Baureihe": "",             # VIP page only
            "Ausstattungslinie": "",    # VIP page only
            "Hubraum": "",              # VIP page only
            "Anzahl_der_Tueren": "",    # VIP page only
            "Anzahl_der_Fahrzeughalter": "",  # VIP page only
            # Financing block - entirely VIP page only
            "Finanzierung": "", "Bank": "", "Darlehensvermittler": "",
            "Fahrzeugpreis": "", "Anzahlung": "", "Jaehrliche_Kilometerleistung": "",
            "Schlussrate": "", "Fester_Sollzins_pa": "", "Effektiver_Jahreszins": "",
            "Gesamtzins": "", "Gesamtbetrag": "", "Laufzeit": "",
            # dedup key components, kept for transparency, strip before
            # final submission if you want a cleaner sheet
            "_dedup_key": (haendler_id, v.get("title", ""), v.get("price_raw", ""),
                            v.get("first_registration", ""), v.get("mileage_km", "")),
        })
    return rows


def dedup_vehicles(all_vehicle_rows: list) -> tuple:
    """Removes exact duplicate vehicles (same dealer, title, price,
    first registration, mileage) caused by the category-navigation bug
    that double/triple-counted the same physical car across categories
    it appeared under. Returns (deduped_rows, duplicates_removed_count)."""
    seen = set()
    deduped = []
    removed = 0
    for row in all_vehicle_rows:
        key = row["_dedup_key"]
        if key in seen:
            removed += 1
            continue
        seen.add(key)
        deduped.append(row)
    return deduped, removed


def main():
    dealers = load_dealers()
    contact_data = load_contact_data()

    print(f"Dealers in dealers_combined.csv: {len(dealers)}")
    print(f"Dealers with scraped contact data: {len(contact_data)}")

    vendor_rows = []
    all_vehicle_rows = []

    for dealer_row in dealers:
        haendler_id = dealer_row.get("haendler_id", "")
        scraped = contact_data.get(haendler_id)

        vendor_rows.append(build_vendor_row(dealer_row, scraped))
        all_vehicle_rows.extend(build_vehicle_rows(dealer_row, scraped))

    deduped_vehicles, removed = dedup_vehicles(all_vehicle_rows)

    # Strip bookkeeping columns before writing - present separately
    # in the console summary instead, keeps the actual CSV clean.
    was_scraped_count = sum(1 for r in vendor_rows if r["_was_scraped"])
    was_deep_count = sum(1 for r in vendor_rows if r["_was_deep_scraped"])

    for r in vendor_rows:
        del r["_was_scraped"]
        del r["_was_deep_scraped"]
    for r in deduped_vehicles:
        del r["_dedup_key"]

    with open(VENDORS_OUT, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(vendor_rows[0].keys()))
        writer.writeheader()
        writer.writerows(vendor_rows)

    if deduped_vehicles:
        with open(VEHICLES_OUT, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=list(deduped_vehicles[0].keys()))
            writer.writeheader()
            writer.writerows(deduped_vehicles)

    print(f"\n=== Vendor table ===")
    print(f"Total rows written: {len(vendor_rows)}")
    print(f"  scraped (light or deep): {was_scraped_count}")
    print(f"  deep-scraped:            {was_deep_count}")
    print(f"  never scraped at all:    {len(vendor_rows) - was_scraped_count}")
    print(f"Saved: {VENDORS_OUT.resolve()}")

    print(f"\n=== Vehicle table ===")
    print(f"Raw vehicle rows before dedup: {len(all_vehicle_rows)}")
    print(f"Duplicate rows removed:        {removed}")
    print(f"Final unique vehicle rows:     {len(deduped_vehicles)}")
    print(f"Saved: {VEHICLES_OUT.resolve()}")

    print(f"\nReminder: several vendor and vehicle fields are intentionally")
    print(f"blank - see the module docstring at the top of this script, and")
    print(f"RPA_Task_Coverage_Status.docx, for exactly which fields still")
    print(f"need the VIP-page scraper (not yet built).")


if __name__ == "__main__":
    main()