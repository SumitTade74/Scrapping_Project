import json
from pathlib import Path

MUST_INCLUDE_IDS = {
    "C0000056", "C0002583", "C0003132", "C0004702", "C0004962",
    "C0005259", "C0005266", "C0005273", "C0005279", "C0005286",
    "C0005960", "C0006629", "C0006857", "C0006875", "C0006882",
    "C0000026", "C0000240", "C0002473", "C0002860", "C0002865",
    "C0002891", "C0003003", "C0003322", "C0004729", "C0005708",
    "C0005816", "C0005823", "C0005964", "C0006443", "C0006777",
    "C0000286", "C0000656", "C0002523", "C0002798", "C0003203",
    "C0003461", "C0003749", "C0003952", "C0004137", "C0004278",
    "C0004506", "C0004774", "C0004866", "C0004948", "C0005449",
    "C0005495", "C0005655", "C0006045", "C0006404", "C0006545",
}

not_scraped = 0
matches = 0
mismatches = []

for haendler_id in sorted(MUST_INCLUDE_IDS):
    fp = Path("raw_dealer_contacts") / f"{haendler_id}.json"
    if not fp.exists():
        not_scraped += 1
        continue

    data = json.loads(fp.read_text(encoding="utf-8"))
    light = data.get("vehicle_count")
    deep = data.get("vehicle_count_found")

    if not data.get("deep_scraped"):
        continue

    if light == deep:
        matches += 1
    else:
        mismatches.append((haendler_id, data.get("slug"), light, deep, data.get("category_breakdown")))

print(f"Not scraped at all (likely no mobile.de profile): {not_scraped}")
print(f"Light/deep totals MATCH: {matches}")
print(f"Light/deep totals MISMATCH: {len(mismatches)}\n")

if mismatches:
    print("=== Mismatches (worth a closer look) ===")
    for haendler_id, slug, light, deep, breakdown in mismatches:
        print(f"{haendler_id} ({slug}): light={light}, deep_found={deep}")
        print(f"  categories: {breakdown}\n")
else:
    print("No mismatches - every deep-scraped rare-category dealer's totals reconcile exactly.")