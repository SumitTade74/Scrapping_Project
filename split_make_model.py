"""
split_make_model.py
Two fixes to task2_vehicles_classified.csv, based on real inspection of the
scraped titles:

1. SUBSTRING FALSE POSITIVES. The original brand matching used plain
   case-insensitive substring search, so short brand names matched inside
   unrelated words: "Niesmann + Bischoff Arto 76 E" -> matched MAN (NiesMANn);
   "BMW ... LiveCockpit ..." -> matched Iveco (LiveCOckpit). Fixed by
   requiring a word boundary around the brand name.

2. MODELS. mobile.de doesn't publish a separate model field - Model is
   derived by removing the brand name from the title and trimming trailing
   equipment/marketing noise.
"""
import pandas as pd
import re

IN_FILE = "task2_vehicles_classified.csv"
OUT_FILE = "task2_vehicles_classified.csv"

COUNTRY_BRANDS = {
    "Deutschland": ["Mercedes-Benz", "Volkswagen", "Audi", "Skoda", "Seat", "Smart", "BMW",
                     "Cupra", "Mini", "Porsche", "Volvo", "Opel", "Ford", "MAN", "Linde",
                     "Schmitz", "Krone", "Dethleffs", "HYMER", "Hobby", "Carado", "Sunlight",
                     "Knaus", "Weinsberg"],
    "Italien": ["Alfa Romeo", "Lancia", "Fiat", "Iveco", "Ducati"],
    "Korea": ["Hyundai", "SsangYong", "Kia"],
    "Japan": ["Toyota", "Honda", "Nissan", "Mazda", "Mitsubishi", "Suzuki", "Subaru",
               "Daihatsu", "Kawasaki", "Yamaha"],
    "Frankreich": ["Peugeot", "Renault", "Citroën", "Citroen", "Dacia"],
}

ALL_BRANDS = sorted(
    ((b, c) for c, brands in COUNTRY_BRANDS.items() for b in brands),
    key=lambda p: -len(p[0])
)

NOISE_START = re.compile(r"[*|]|\s+\d+\s*kW|\s+\(", re.IGNORECASE)


def clean_title(title):
    if not isinstance(title, str):
        return ""
    return re.sub(r"^NEU(?=[A-ZÄÖÜ])", "", title.strip())


def match_brand(title):
    """Word-boundary brand match - fixes the Niesmann/LiveCockpit bugs."""
    if not title:
        return None, None
    for brand, country in ALL_BRANDS:
        pattern = r"(?<![A-Za-zÄÖÜäöü])" + re.escape(brand) + r"(?![A-Za-zÄÖÜäöü])"
        if re.search(pattern, title, re.IGNORECASE):
            return brand, country
    return None, None


def extract_model(title, brand):
    if not title or not isinstance(brand, str) or not brand:
        return None
    pattern = r"(?<![A-Za-zÄÖÜäöü])" + re.escape(brand) + r"(?![A-Za-zÄÖÜäöü])"
    m = re.search(pattern, title, re.IGNORECASE)
    if not m:
        return None
    rest = title[m.end():].strip(" .,-–—")
    cut = NOISE_START.search(rest)
    if cut:
        rest = rest[:cut.start()]
    return rest.strip(" .,-–—") or None


def main():
    df = pd.read_csv(IN_FILE)
    print(f"Rows: {len(df)}")

    titles_clean = df["title_raw"].apply(clean_title)
    matched = titles_clean.apply(match_brand)

    new_markes = matched.apply(lambda t: t[0])
    new_country = matched.apply(lambda t: t[1])
    new_models = [extract_model(t, b) for t, b in zip(titles_clean, new_markes)]

    changed = (df["Markes"].fillna("") != new_markes.fillna(""))
    print(f"Markes corrected on {changed.sum()} rows")

    df["Markes"] = new_markes
    df["Herkunftsland"] = new_country
    df["Models"] = new_models

    print(f"Models filled: {df['Models'].notna().sum()} / {len(df)} "
           f"({df['Models'].notna().sum()/len(df)*100:.1f}%)")

    df.to_csv(OUT_FILE, index=False)
    print(f"Saved: {OUT_FILE}")


if __name__ == "__main__":
    main()