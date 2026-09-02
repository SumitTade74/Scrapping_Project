import json, glob

print("=== Checking 'Bus' hits for false positives (e.g. 'Business') ===\n")
for fp in glob.glob("raw_vehicle_pages/*.json") + glob.glob("raw_dealer_contacts/*.json"):
    try:
        data = json.loads(open(fp, encoding="utf-8").read())
    except Exception:
        continue
    texts = list(data.get("category_breakdown", {}).keys())
    for v in data.get("vehicles", []):
        texts.append((v.get("raw_text") or "") + (v.get("title") or ""))
    for text in texts:
        idx = text.lower().find("bus")
        if idx != -1:
            snippet = text[max(0, idx - 20):idx + 25].replace("\n", " ")
            print(f"{fp}: ...{snippet}...")

print("\n=== Searching dealer names for motorcycle-related businesses ===\n")
MOTO_HINTS = ["motorrad", "biker", "zweirad", "motorbike", "harley", "kawasaki", "ducati", "yamaha"]
with open("dealers_combined.csv", encoding="utf-8-sig") as f:
    import csv
    for row in csv.DictReader(f):
        name = (row.get("name") or "").lower()
        if any(h in name for h in MOTO_HINTS):
            print(f"{row['haendler_id']}: {row['name']}")