"""
prep_data.py
Cleans up messy scraped text fields into real numbers/categories, once,
so every dashboard-building script afterward can just load prepared.pkl
instead of re-cleaning 6,586 rows every time.
"""
import pandas as pd
import re
import pickle

REFERENCE_YEAR = 2026
REFERENCE_MONTH = 8  # "today" for this case study, per the task's due date

FUEL_MAP = {
    "benzin": "Benzin", "petrol": "Benzin",
    "diesel": "Diesel",
    "hybrid": "Hybrid", "plug-in-hybrid": "Plug-in-Hybrid",
    "elektro": "Elektro", "electric": "Elektro",
    "lpg": "Gas (LPG/CNG)", "autogas": "Gas (LPG/CNG)", "cng": "Gas (LPG/CNG)", "erdgas": "Gas (LPG/CNG)",
}
ELEKTRIFIZIERT = {"Hybrid", "Plug-in-Hybrid", "Elektro"}

# "Citroën" and "Citroen" (accent variant) were being counted as two
# different manufacturers in the raw data - merged here for the dashboard
# only. The original task2_vehicles_classified.csv is left untouched.
MARKES_DISPLAY_FIX = {"Citroen": "Citroën"}


def parse_price(raw):
    """'9.290\xa0€' -> 9290 ; '€61,900¹' -> 61900 ; 'Preis auf Anfrage' -> None."""
    if pd.isna(raw):
        return None
    digits = re.sub(r"[^\d]", "", str(raw))
    return int(digits) if digits else None


def parse_power_kw(raw):
    """'110 kW (150 PS)' -> 110"""
    if pd.isna(raw):
        return None
    m = re.match(r"^\s*(\d+)\s*kW", str(raw))
    return int(m.group(1)) if m else None


def parse_age_years(raw):
    """'03/2024' -> age in years as of Aug 2026 (fractional)."""
    if pd.isna(raw):
        return None
    m = re.match(r"^(\d{2})/(\d{4})$", str(raw).strip())
    if not m:
        return None
    month, year = int(m.group(1)), int(m.group(2))
    return round((REFERENCE_YEAR - year) + (REFERENCE_MONTH - month) / 12, 2)


def normalize_fuel(raw):
    """'BENZIN' / 'benzin' / 'Benzin' -> 'Benzin', all in one bucket."""
    if pd.isna(raw):
        return "Unbekannt"
    key = str(raw).strip().lower()
    return FUEL_MAP.get(key, "Sonstige")


def main():
    veh = pd.read_csv("task2_vehicles_classified.csv")
    vend = pd.read_csv("task1_vendors.csv")

    veh["Fahrzeugalter_Jahre"] = veh["Erstzulassung"].apply(parse_age_years)
    veh["Kraftstoffart_Normalisiert"] = veh["Kraftstoffart"].apply(normalize_fuel)
    veh["Ist_Elektrifiziert"] = veh["Kraftstoffart_Normalisiert"].apply(
        lambda x: 1 if x in ELEKTRIFIZIERT else 0
    )
    veh["Leistung_kW"] = veh["Leistung"].apply(parse_power_kw)
    veh["War_Netto"] = veh["Preis"].astype(str).str.contains("Netto", na=False).map(
        {True: "Ja", False: "Nein"}
    )
    veh["Preis_EUR"] = veh["Preis"].apply(parse_price)
    veh["Markes_Anzeige"] = veh["Markes"].replace(MARKES_DISPLAY_FIX)

    vend_out = vend[["Haendler_ID", "Haendlername", "Staedte", "Bundesland", "Anzahl_der_Fahrzeuge"]].copy()

    with open("prepared.pkl", "wb") as f:
        pickle.dump({"veh": veh, "vend": vend_out}, f)
    print("Saved prepared.pkl —", len(veh), "vehicles,", len(vend_out), "vendors")


if __name__ == "__main__":
    main()