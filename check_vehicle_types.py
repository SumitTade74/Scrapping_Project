import json, glob

NON_PKW_KEYWORDS = [
    "Motorrad", "Chopper", "Mofa", "Roller", "Scooter", "Quad", "Trike",
    "Wohnmobil", "Wohnwagen", "Kastenwagen", "Alkoven", "Mobilheim",
    "Lkw", "Anhänger", "Auflieger", "Sattelzug", "Baumaschine", "Stapler", "Bus",
]

found = {}
for fp in glob.glob("raw_dealer_contacts/*.json") + glob.glob("raw_vehicle_pages/*.json"):
    try:
        data = json.loads(open(fp, encoding="utf-8").read())
    except Exception:
        continue
    haystacks = list(data.get("category_breakdown", {}).keys())
    for v in data.get("vehicles", []):
        haystacks.append((v.get("raw_text") or "") + (v.get("title") or ""))
    for text in haystacks:
        for kw in NON_PKW_KEYWORDS:
            if kw.lower() in text.lower():
                found.setdefault(kw, set()).add(fp)

if not found:
    print("No non-PKW keywords found anywhere in scraped output so far.")
else:
    for kw, files in sorted(found.items()):
        print(f"{kw}: {len(files)} file(s) - e.g. {next(iter(files))}")