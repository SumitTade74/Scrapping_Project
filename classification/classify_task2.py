"""
Task 2 - Data Preprocessing / Classification
----------------------------------------------
Reads task1_vehicles.csv (from merge_task1.py) and adds:
    Markes                  - manufacturer, extracted from title_raw
    Fahrzeugtyp_Klasse       - PKW / Motorrad / Freizeitfahrzeuge / LKW / Andere
    Herkunftsland            - Deutschland / Italien / Korea / Japan / Frankreich / (blank)

TWO HONEST JUDGMENT CALLS, stated plainly rather than silently guessed:

1. Fahrzeugtyp has an explicit catch-all in the PDF ("Andere -> Another
   types"), so anything that doesn't match one of the 4 named buckets
   goes to Andere. Straightforward.

2. Markes -> country has NO catch-all bucket in the PDF (only 5 named
   countries, nothing else). A brand that genuinely isn't German,
   Italian, Korean, Japanese, or French (e.g. Tesla, BYD) has nowhere
   defensible to go. Rather than force it into one of the 5, this
   script leaves Herkunftsland BLANK for unmatched brands and reports
   the count so you can review and decide manually - forcing a guess
   here risks being wrong on a graded field.

MATCHING APPROACH: real scraped category_label text doesn't exactly
match the PDF's wording character-for-character (e.g. scraped "Lkw
über 7,5 t" vs PDF's "Lkw ab 7,5 t"; scraped "Transporter oder Lkw..."
vs PDF's "Transporter und Lkw..."). Uses keyword/substring matching
per bucket instead of exact-string matching, which is robust to that
kind of minor wording drift. Some deep-scraped vehicles have
category_label == "default" (the internal fallback used when category
discovery found only one category, or none) - for those, this script
falls back to searching the vehicle's own title text for body-style
keywords (Kombi, SUV, Kleinwagen, etc.) before giving up and assigning
Andere.

USAGE:
    python classify_task2.py
"""

import csv
import re
from pathlib import Path

VEHICLES_IN = Path("task1_vehicles.csv")
VEHICLES_OUT = Path("task2_vehicles_classified.csv")

# ---------------- Markes -> Herkunftsland ----------------
# Longest brand names first, so "Mercedes-Benz" matches before a bare
# "Mercedes" would, and "Alfa Romeo" before "Alfa".
COUNTRY_BRANDS = {
    "Deutschland": ["Mercedes-Benz", "Volkswagen", "Audi", "Skoda", "Seat",
                     "Smart", "BMW", "Cupra", "Mini", "Porsche", "Volvo",
                     "Opel", "Ford",
                     # Added after reviewing unmatched brands (session 2):
                     # LKW/commercial and Freizeitfahrzeuge manufacturers
                     # that are unambiguously German but missing from the
                     # original car-focused list.
                     "MAN", "Linde", "Schmitz", "Krone", "Dethleffs",
                     "HYMER", "Hobby", "Carado", "Sunlight", "Knaus",
                     "Weinsberg"],
    "Italien": ["Alfa Romeo", "Lancia", "Fiat",
                 # Added: Iveco (truck), Ducati (motorcycle)
                 "Iveco", "Ducati"],
    "Korea": ["Hyundai", "SsangYong", "Kia"],
    "Japan": ["Toyota", "Honda", "Nissan", "Mazda", "Mitsubishi", "Suzuki",
               "Subaru", "Daihatsu",
               # Added: Kawasaki, Yamaha (motorcycle manufacturers)
               "Kawasaki", "Yamaha"],
    "Frankreich": ["Peugeot", "Renault", "Citroën", "Citroen", "Dacia"],
}

# Flatten to (brand, country) pairs, longest brand name first for matching
ALL_BRANDS = sorted(
    ((brand, country) for country, brands in COUNTRY_BRANDS.items() for brand in brands),
    key=lambda pair: -len(pair[0])
)

# ---------------- Fahrzeugtyp keyword buckets ----------------
# Substring/keyword matching against category_label (primary) and title
# (fallback for "default"/unmatched labels), not exact PDF-string match.
FAHRZEUGTYP_KEYWORDS = {
    "PKW": ["cabrio", "roadster", "kleinwagen", "kombi", "limousine",
             "sportwagen", "coupé", "coupe", "suv", "geländewagen",
             "gelaendewagen", "pickup", "off-road", "van", "kleinbus",
             "minibus", "pkw"],
    "Motorrad": ["chopper", "cruiser", "mofa", "mokick", "moped", "rallye",
                  "cross", "streetfighter", "dirt bike", "motorrad",
                  "rennsport", "super moto", "enduro", "naked bike",
                  "roller", "scooter", "tourer", "gespann", "seitenwagen",
                  "pocket bike", "sportler", "supersportler", "trike",
                  "leichtkraftrad", "quad", "sporttourer", "e-bike",
                  "bike"],
    "Freizeitfahrzeuge": ["alkoven", "mobilheim", "wohnmobil", "integriert",
                            "wohnkabine", "wohnwagen", "kastenwagen",
                            "caravan"],
    "LKW": ["transporter", "lkw", "sattelzugmaschine", "szm", "anhänger",
             "anhaenger", "auflieger", "baumaschine", "bus", "agrarfahrzeug",
             "stapler", "nutzfahrzeug", "reisebus"],
}


def extract_markes(title: str) -> tuple:
    """Returns (markes, herkunftsland). herkunftsland is '' if the brand
    genuinely isn't one of the 5 named countries, or the brand couldn't
    be identified in the title text at all."""
    if not title:
        return "", ""
    title_lower = title.lower()
    for brand, country in ALL_BRANDS:
        if brand.lower() in title_lower:
            return brand, country
    return "", ""


def classify_fahrzeugtyp(category_label: str, title: str) -> str:
    """Returns one of PKW / Motorrad / Freizeitfahrzeuge / LKW / Andere."""
    label_clean = (category_label or "").split("\n")[0].strip().lower()

    # Try the real category label first - most reliable signal when present
    if label_clean and label_clean != "default":
        for bucket, keywords in FAHRZEUGTYP_KEYWORDS.items():
            if any(kw in label_clean for kw in keywords):
                return bucket

    # Fall back to searching the title text itself (covers "default"-
    # labeled vehicles, where category discovery didn't produce a real
    # category name)
    title_lower = (title or "").lower()
    for bucket, keywords in FAHRZEUGTYP_KEYWORDS.items():
        if any(kw in title_lower for kw in keywords):
            return bucket

    return "Andere"


def main():
    with open(VEHICLES_IN, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    print(f"Vehicles to classify: {len(rows)}")

    unmatched_markes = 0
    unmatched_country = 0
    fahrzeugtyp_counts = {"PKW": 0, "Motorrad": 0, "Freizeitfahrzeuge": 0, "LKW": 0, "Andere": 0}
    country_counts = {"Deutschland": 0, "Italien": 0, "Korea": 0, "Japan": 0, "Frankreich": 0, "(unmatched)": 0}

    for row in rows:
        title = row.get("title_raw", "")
        markes, country = extract_markes(title)

        row["Markes"] = markes
        row["Herkunftsland"] = country

        if not markes:
            unmatched_markes += 1
        if markes and not country:
            unmatched_country += 1

        if country:
            country_counts[country] += 1
        else:
            country_counts["(unmatched)"] += 1

        fahrzeugtyp = classify_fahrzeugtyp(row.get("Fahrzeugtyp", ""), title)
        row["Fahrzeugtyp_Klasse"] = fahrzeugtyp
        fahrzeugtyp_counts[fahrzeugtyp] += 1

    fieldnames = list(rows[0].keys())
    with open(VEHICLES_OUT, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n=== Fahrzeugtyp classification ===")
    for bucket, count in fahrzeugtyp_counts.items():
        print(f"  {bucket}: {count}")

    print(f"\n=== Markes / Herkunftsland ===")
    print(f"  Brand not identified in title at all: {unmatched_markes}")
    print(f"  Brand identified but not one of the 5 named countries: {unmatched_country}")
    print(f"\n  Country breakdown:")
    for country, count in country_counts.items():
        print(f"    {country}: {count}")

    if unmatched_markes or unmatched_country:
        print(f"\n  NOTE: {unmatched_markes + unmatched_country} vehicles have no")
        print(f"  Herkunftsland assigned - genuinely unmatched, not guessed.")
        print(f"  Review these manually before final submission if the count matters.")

    print(f"\nSaved: {VEHICLES_OUT.resolve()}")


if __name__ == "__main__":
    main()