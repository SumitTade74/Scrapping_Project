import json
from pathlib import Path

CHECK_IDS = [
    "C0000056",  # Zweirad Köstler (motorcycle)
    "C0002716",  # BMW Motorradzentrum Dortmund (motorcycle)
    "C0003315",  # Ducati Bochum (motorcycle)
    "C0000026",  # MS-Reisemobile (camper)
    "C0002860",  # Camping Centrum Münster (camper)
    "C0000286",  # Abu Rashed Nutzfahrzeughandel (Lkw)
]

for haendler_id in CHECK_IDS:
    fp = Path("raw_dealer_contacts") / f"{haendler_id}.json"
    if not fp.exists():
        print(f"{haendler_id}: not scraped yet")
        continue
    data = json.loads(fp.read_text(encoding="utf-8"))
    print(f"{haendler_id} ({data.get('slug')}):")
    print(f"  light-pass vehicle_count : {data.get('vehicle_count')}")
    print(f"  deep category_breakdown : {data.get('category_breakdown')}")
    print(f"  deep vehicle_count_found: {data.get('vehicle_count_found')}")
    print(f"  confirmed_zero_listings : {data.get('confirmed_zero_listings')}")
    print()