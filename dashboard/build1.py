"""
build1.py
Reads prepared.pkl and creates the Overview, Data_Vehicles, and Data_Vendors
sheets - the "raw ingredients" sheets that every dashboard sheet afterward
will reference by formula.
"""
import pickle
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

with open("prepared.pkl", "rb") as f:
    data = pickle.load(f)
veh = data["veh"]
vend = data["vend"]

FONT_NAME = "Arial"
HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(name=FONT_NAME, bold=True, color="FFFFFF", size=10)
TITLE_FONT = Font(name=FONT_NAME, bold=True, size=14, color="1F4E78")
SUBTITLE_FONT = Font(name=FONT_NAME, italic=True, size=10, color="666666")
NOTE_FONT = Font(name=FONT_NAME, italic=True, size=9, color="806000")
NOTE_FILL = PatternFill("solid", fgColor="FFF2CC")
HELPER_FONT = Font(name=FONT_NAME, size=9, color="999999")
HELPER_FILL = PatternFill("solid", fgColor="F2F2F2")
BODY_FONT = Font(name=FONT_NAME, size=10)
SECTION_FONT = Font(name=FONT_NAME, bold=True, size=12, color="1F4E78")

wb = Workbook()


def style_header_row(ws, row, ncols, start_col=1):
    """Applies the dark-blue header look to a whole row of header cells."""
    for c in range(start_col, start_col + ncols):
        cell = ws.cell(row=row, column=c)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def autosize(ws, widths):
    """Sets column widths so text isn't cut off. widths is like {'A': 20, 'B': 15}."""
    for col, w in widths.items():
        ws.column_dimensions[col].width = w


# ========================= SHEET: Overview =========================
ws = wb.active
ws.title = "Overview"
ws["B2"] = "Alphabots GmbH — RPA Developer Case Study"
ws["B2"].font = TITLE_FONT
ws["B3"] = "Task 3: Dashboard — North Rhine-Westphalia (Nordrhein-Westfalen)"
ws["B3"].font = Font(name=FONT_NAME, size=12, color="444444")
ws["B4"] = "Candidate: Sumit Rajendra Tade   |   Assignee: Jeannette Rudolf   |   Due: 12.08.2026"
ws["B4"].font = SUBTITLE_FONT

rows = [
    ("", ""),
    ("Data basis", ""),
    ("Vehicles (classified, from deep-scraped dealers)", f"{len(veh):,}"),
    ("Dealers (total in NRW directory)", f"{len(vend):,}"),
    ("Dealers with a recorded vehicle count", f"{vend['Anzahl_der_Fahrzeuge'].notna().sum():,}"),
    ("", ""),
    ("Contents of this workbook", ""),
    ("Dashboard_Vendors", "Top 10 / bottom 10 dealers by number of vehicles"),
    ("Dashboard_Deals", "Best / worst offers (passenger cars, price per kW)"),
    ("Dashboard_Efficiency", "Electric / hybrid vehicles — shares and breakdown"),
    ("Dashboard_Manufacturers", "Highest / lowest manufacturers and their top category"),
    ("Data_Vehicles / Data_Vendors", "Cleaned source data that all dashboards reference by formula"),
    ("Assumptions_Notes", 'Every assumption and known data gap '),
]
r = 6
for label, val in rows:
    if label in ("Data basis", "Contents of this workbook"):
        ws.cell(row=r, column=2, value=label).font = SECTION_FONT
    elif label == "":
        pass
    else:
        ws.cell(row=r, column=2, value=label).font = BODY_FONT
        ws.cell(row=r, column=4, value=val).font = BODY_FONT
    r += 1

autosize(ws, {"A": 3, "B": 45, "C": 3, "D": 45})

ws.cell(row=r + 1, column=2,
         value="Important: this workbook contains deliberate methodological decisions "
               "(e.g. how \"best deal\" and \"efficient vehicle\" were defined), because the "
               "task brief does not specify a formula for either. See the Assumptions_Notes "
               "sheet.").font = NOTE_FONT
ws.cell(row=r + 1, column=2).alignment = Alignment(wrap_text=True)
ws.cell(row=r + 1, column=2).fill = NOTE_FILL
ws.merge_cells(start_row=r + 1, start_column=2, end_row=r + 1, end_column=8)
ws.row_dimensions[r + 1].height = 45

# ========================= SHEET: Data_Vehicles =========================
ws = wb.create_sheet("Data_Vehicles")
headers = [
    "Dealer_ID (Händler_ID)", "Dealer_Name (Händlername)", "Manufacturer (Markes)",
    "Model (Modell)", "Vehicle_Class (Fahrzeugtyp_Klasse)", "Country_of_Origin (Herkunftsland)",
    "Listing_Title (Titel)", "First_Registration (Erstzulassung)", "Age_Years (Alter in Jahren)",
    "Mileage_km (Kilometerstand)", "Fuel_Type_Raw (Kraftstoffart, Original)",
    "Fuel_Type (Kraftstoffart, bereinigt)", "Is_Electrified (Elektrifiziert)",
    "Power_Raw (Leistung, Original)", "Power_kW (Leistung kW)", "Price_Raw (Preis, Original)",
    "Was_Net_Price (Nettopreis?)", "Price_EUR (Preis EUR)",
    "Comparable_Price_EUR (Vergleichspreis)", "Price_per_kW (Preis je kW)",
    "PKW_Deal_Rank_Helper (Hilfswert)",
]
for i, h in enumerate(headers, start=1):
    ws.cell(row=1, column=i, value=h)
style_header_row(ws, 1, len(headers))
ws.freeze_panes = "A2"   # keeps row 1 visible while scrolling through 6,586 rows

n = len(veh)
last_row = n + 1

# Maps: Excel column number -> which pandas column to pull from
cols_direct = {
    1: "Haendler_ID", 2: "Haendlername", 3: "Markes_Anzeige", 4: "Models",
    5: "Fahrzeugtyp_Klasse", 6: "Herkunftsland", 7: "title_raw", 8: "Erstzulassung",
    9: "Fahrzeugalter_Jahre", 10: "Kilometerstand", 11: "Kraftstoffart",
    12: "Kraftstoffart_Normalisiert", 13: "Ist_Elektrifiziert", 14: "Leistung",
    15: "Leistung_kW", 16: "Preis", 17: "War_Netto", 18: "Preis_EUR",
}

for idx, row_data in enumerate(veh.itertuples(index=False), start=2):
    d = row_data._asdict()
    for col, field in cols_direct.items():
        val = d.get(field)
        if pd.isna(val):
            val = None
        ws.cell(row=idx, column=col, value=val).font = BODY_FONT

    # Column S: Comparable price - Netto prices grossed up by 19% VAT so
    # Netto- and Brutto-listed vehicles compare fairly.
    ws.cell(row=idx, column=19,
             value=f'=IF(R{idx}="","",IF(Q{idx}="Ja",R{idx}*1.19,R{idx}))').font = BODY_FONT

    # Column T: Price per kW - the deal metric (lower = better value)
    ws.cell(row=idx, column=20,
             value=f'=IF(OR(O{idx}="",O{idx}=0,S{idx}=""),"",S{idx}/O{idx})').font = BODY_FONT

    # Column U: helper - PKW only, with a tiny unique offset added so the
    # LARGE/SMALL ranking formulas later don't get confused by tied values.
    ws.cell(row=idx, column=21,
             value=f'=IF(AND(E{idx}="PKW",T{idx}<>""),T{idx}+ROW()/100000000,"")').font = HELPER_FONT
    ws.cell(row=idx, column=21).fill = HELPER_FILL

autosize(ws, {get_column_letter(i): w for i, w in {
    1: 16, 2: 28, 3: 18, 4: 26, 5: 22, 6: 20, 7: 45, 8: 20, 9: 18, 10: 20,
    11: 22, 12: 24, 13: 18, 14: 20, 15: 16, 16: 20, 17: 18, 18: 16, 19: 22, 20: 18, 21: 24,
}.items()})

# ========================= SHEET: Data_Vendors =========================
ws = wb.create_sheet("Data_Vendors")
headers = ["Dealer_ID (Händler_ID)", "Dealer_Name (Händlername)", "City (Stadt)",
           "State (Bundesland)", "Vehicle_Count (Anzahl der Fahrzeuge)", "Rank_Helper (Hilfswert)"]
for i, h in enumerate(headers, start=1):
    ws.cell(row=1, column=i, value=h)
style_header_row(ws, 1, len(headers))
ws.freeze_panes = "A2"

nv = len(vend)
for idx, row_data in enumerate(vend.itertuples(index=False), start=2):
    d = row_data._asdict()
    for col, field in [(1, "Haendler_ID"), (2, "Haendlername"), (3, "Staedte"),
                        (4, "Bundesland"), (5, "Anzahl_der_Fahrzeuge")]:
        val = d[field]
        if pd.isna(val):
            val = None
        ws.cell(row=idx, column=col, value=val).font = BODY_FONT
    ws.cell(row=idx, column=6,
             value=f'=IF(E{idx}="","",E{idx}+ROW()/10000000)').font = HELPER_FONT
    ws.cell(row=idx, column=6).fill = HELPER_FILL

autosize(ws, {"A": 16, "B": 32, "C": 20, "D": 22, "E": 26, "F": 20})

# ---- number formats and column widths on the two data sheets ----
VEH_FORMATS = {9: "0.0", 10: '#,##0" km"', 15: '#,##0" kW"',
               18: '#,##0" \u20ac"', 19: '#,##0" \u20ac"', 20: '#,##0.00" \u20ac/kW"'}
VEH_WIDTHS = [18, 28, 18, 26, 22, 20, 45, 20, 18, 20, 22,
              24, 18, 20, 16, 20, 18, 16, 22, 18, 24]
VEND_FORMATS = {5: "#,##0"}
VEND_WIDTHS = [16, 32, 20, 22, 26, 20]

for sheet, formats, widths in [("Data_Vehicles", VEH_FORMATS, VEH_WIDTHS),
                               ("Data_Vendors", VEND_FORMATS, VEND_WIDTHS)]:
    dws = wb[sheet]
    for i, w in enumerate(widths, start=1):
        dws.column_dimensions[get_column_letter(i)].width = w
    for col, fmt in formats.items():
        for row in range(2, dws.max_row + 1):
            dws.cell(row=row, column=col).number_format = fmt

wb.save("stage1.xlsx")
print(f"Stage 1 saved. Vehicles: {n}, Vendors: {nv}")