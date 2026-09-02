import csv

CATEGORIES = {
    "motorcycle": (["motorrad", "zweirad", "biker", "motorbike", "ducati", "harley"], 15),
    "camper": (["wohnmobil", "reisemobil", "caravan", "camping"], 15),
    "lkw": (["nutzfahrzeug", "lkw", "spedition", "baumaschine", "landmaschine", "agrar", "transporter"], 20),
}

def spread_sample(ids, n):
    if len(ids) <= n:
        return ids
    step = len(ids) / n
    return [ids[int(i * step)] for i in range(n)]

with open("dealers_combined.csv", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

all_chosen = {}
for label, (keywords, n) in CATEGORIES.items():
    matches = [r["haendler_id"] for r in rows if any(k in (r.get("name") or "").lower() for k in keywords)]
    chosen = spread_sample(matches, n)
    all_chosen[label] = chosen
    print(f"{label}: {len(matches)} total matches, {len(chosen)} selected")

print("\n--- Paste this into scrape_dealer_contacts.py ---\n")
print("MUST_INCLUDE_IDS = {")
for label, ids in all_chosen.items():
    print(f"    # {label} ({len(ids)})")
    for i in ids:
        print(f'    "{i}",')
print("}")