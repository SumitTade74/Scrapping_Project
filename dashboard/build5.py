"""
build5.py
Adds Raw_Data_Vehicles and Raw_Data_Vendors - the complete, unfiltered
output of the scraper/classifier, every column, exactly as produced.
Reads the CSVs fresh (not prepared.pkl) so nothing dashboard-specific
is mixed in.
"""
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment

FONT_NAME = "Arial"
HEADER_FILL = PatternFill("solid", fgColor="806000")
HEADER_FONT = Font(name=FONT_NAME, bold=True, color="FFFFFF", size=9)
TITLE_FONT = Font(name=FONT_NAME, bold=True, size=14, color="1F4E78")
SUBTITLE_FONT = Font(name=FONT_NAME, italic=True, size=10, color="666666")
NOTE_FONT = Font(name=FONT_NAME, italic=True, size=9, color="806000")
NOTE_FILL = PatternFill("solid", fgColor="FFF2CC")
BODY_FONT = Font(name=FONT_NAME, size=9)

veh = pd.read_csv("task2_vehicles_classified.csv")
vend = pd.read_csv("task1_vendors.csv")

VEH_HEADER_MAP = {
    "Haendler_ID": "Dealer_ID (Händler_ID)", "Haendlername": "Dealer_Name (Händlername)",
    "PLZ": "Postal_Code (PLZ)", "Markes": "Manufacturer (Markes)", "Models": "Model (Modell)",
    "title_raw": "Listing_Title (Titel)", "Fahrzeugtyp": "Vehicle_Type_Raw (Fahrzeugtyp, Original)",
    "Fahrzeugzustand": "Vehicle_Condition (Fahrzeugzustand)",
    "Erstzulassung": "First_Registration (Erstzulassung)", "Kilometerstand": "Mileage_km (Kilometerstand)",
    "Kraftstoffart": "Fuel_Type (Kraftstoffart)", "CO2_Emissionen": "CO2_Emissions (CO2-Emissionen)",
    "Preis": "Price (Preis)", "Leistung": "Power (Leistung)",
    "Anzahl_Sitzplaetze": "Seats (Anzahl Sitzplätze)", "Getriebe": "Transmission (Getriebe)",
    "Schadstoffklasse": "Emission_Class (Schadstoffklasse)", "Farbe": "Colour (Farbe)",
    "Baureihe": "Series (Baureihe)", "Ausstattungslinie": "Trim_Level (Ausstattungslinie)",
    "Hubraum": "Displacement (Hubraum)", "Anzahl_der_Tueren": "Doors (Anzahl der Türen)",
    "Anzahl_der_Fahrzeughalter": "Previous_Owners (Anzahl der Fahrzeughalter)",
    "Finanzierung": "Financing_Offer (Finanzierung)", "Bank": "Bank",
    "Darlehensvermittler": "Loan_Broker (Darlehensvermittler)",
    "Fahrzeugpreis": "Financed_Vehicle_Price (Fahrzeugpreis)", "Anzahlung": "Down_Payment (Anzahlung)",
    "Jaehrliche_Kilometerleistung": "Annual_Mileage_Allowance (Jährliche Kilometerleistung)",
    "Schlussrate": "Final_Installment (Schlussrate)",
    "Fester_Sollzins_pa": "Fixed_Borrowing_Rate_pa (Fester Sollzins p.a.)",
    "Effektiver_Jahreszins": "Effective_Annual_Interest (Effektiver Jahreszins)",
    "Gesamtzins": "Total_Interest (Gesamtzins)", "Gesamtbetrag": "Total_Amount (Gesamtbetrag)",
    "Laufzeit": "Term_Months (Laufzeit)", "Herkunftsland": "Country_of_Origin (Herkunftsland)",
    "Fahrzeugtyp_Klasse": "Vehicle_Class (Fahrzeugtyp_Klasse)",
}

VEND_HEADER_MAP = {
    "Haendler_ID": "Dealer_ID (Händler_ID)", "Haendlername": "Dealer_Name (Händlername)",
    "Standort": "Street_Address (Standort)", "PLZ": "Postal_Code (PLZ)",
    "Staedte": "City (Städte)", "Bundesland": "State (Bundesland)", "Land": "Country (Land)",
    "Telephone_Number": "Telephone (Telefonnummer)",
    "2_Telephone_Number": "Second_Telephone (2. Telefonnummer)",
    "MobilTelefon": "Mobile_Phone (MobilTelefon)", "Fax_Number": "Fax (Faxnummer)",
    "Email_ID": "Email", "Hauptseite": "Homepage (Hauptseite)",
    "Mobile_de_Links": "mobile.de_Link (Mobile.de_Links)",
    "Anzahl_der_Fahrzeuge": "Vehicle_Count (Anzahl der Fahrzeuge)",
}

wb = load_workbook("Alphabots_Task3_Dashboard.xlsx")


def write_raw_sheet(name, df, header_map, note):
    ws = wb.create_sheet(name)
    ws["B2"] = name.replace("_", " ")
    ws["B2"].font = TITLE_FONT
    ws["B3"] = f"Full raw scraped data — every column exactly as collected, {len(df)} rows."
    ws["B3"].font = SUBTITLE_FONT

    ws["B5"] = note
    ws["B5"].font = NOTE_FONT
    ws["B5"].fill = NOTE_FILL
    ws["B5"].alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=5, start_column=2, end_row=5, end_column=min(2 + len(df.columns) - 1, 12))
    ws.row_dimensions[5].height = 45

    header_row = 7
    cols = list(df.columns)
    for i, c in enumerate(cols, start=1):
        cell = ws.cell(row=header_row, column=i, value=header_map.get(c, c))
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.freeze_panes = ws.cell(row=header_row + 1, column=1)

    for r_idx, row in enumerate(df.itertuples(index=False), start=header_row + 1):
        for c_idx, val in enumerate(row, start=1):
            if pd.isna(val):
                val = None
            ws.cell(row=r_idx, column=c_idx, value=val).font = BODY_FONT

    for i in range(1, len(cols) + 1):
        col_letter = ws.cell(row=header_row, column=i).column_letter
        ws.column_dimensions[col_letter].width = 18
    ws.column_dimensions["A"].width = 3


write_raw_sheet(
    "Raw_Data_Vehicles", veh, VEH_HEADER_MAP,
    'This is the complete, unfiltered output of the vehicle scraper/classifier — every column, '
    'including the ones left out of the curated Data_Vehicles sheet used by the dashboard '
    'formulas. Columns from CO2_Emissions onward through Term_Months are 0% populated for every '
    'row — these are the vehicle detail (VIP) page fields described in Assumptions_Notes, which '
    'the current scraper does not reach. This is shown here as direct, visible evidence of that '
    'gap, not summarised.')

write_raw_sheet(
    "Raw_Data_Vendors", vend, VEND_HEADER_MAP,
    'This is the complete, unfiltered output of the dealer scraper — every column, including '
    'contact and address fields left out of the curated Data_Vendors sheet used by the dashboard '
    'formulas. Second_Telephone, Mobile_Phone, Fax and Email are sparsely filled because most '
    'dealers simply do not list them on their mobile.de profile  see Assumptions_Notes for the '
    'fill-rate check that confirmed this.')

order = ["Overview", "Dashboard_Vendors", "Dashboard_Deals", "Dashboard_Efficiency",
         "Dashboard_Manufacturers", "Assumptions_Notes", "Data_Vehicles", "Data_Vendors",
         "Raw_Data_Vehicles", "Raw_Data_Vendors"]
wb._sheets = [wb[n] for n in order]
for w in wb.worksheets:
    w.sheet_view.showGridLines = False

wb.save("Alphabots_Task3_Dashboard.xlsx")
print("Saved with raw sheets added.")
print("Sheets:", wb.sheetnames)