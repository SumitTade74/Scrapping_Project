import csv

CATEGORY_HINTS = {
    "Freizeitfahrzeuge (campers/caravans)": [
        "wohnmobil", "reisemobil", "caravan", "camping",
    ],
    "Lkw / heavy vehicles": [
        "nutzfahrzeug", "lkw", "spedition", "baumaschine",
        "landmaschine", "agrar", "transporter",
    ],
}

with open("dealers_combined.csv", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

for category, keywords in CATEGORY_HINTS.items():
    print(f"\n=== {category} ===")
    count = 0
    for row in rows:
        name = (row.get("name") or "").lower()
        if any(k in name for k in keywords):
            print(f"{row['haendler_id']}: {row['name']}")
            count += 1
    print(f"({count} found)")