"""
build3.py
Adds Dashboard_Efficiency (electric/hybrid share) and Dashboard_Manufacturers
(highest/lowest manufacturer by vehicle count + their top category).
"""
import pickle
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

with open("prepared.pkl", "rb") as f:
    data = pickle.load(f)
veh = data["veh"]

FONT_NAME = "Arial"
HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(name=FONT_NAME, bold=True, color="FFFFFF", size=10)
TITLE_FONT = Font(name=FONT_NAME, bold=True, size=14, color="1F4E78")
SECTION_FONT = Font(name=FONT_NAME, bold=True, size=12, color="1F4E78")
SUBTITLE_FONT = Font(name=FONT_NAME, italic=True, size=10, color="666666")
NOTE_FONT = Font(name=FONT_NAME, italic=True, size=9, color="806000")
NOTE_FILL = PatternFill("solid", fgColor="FFF2CC")
GOOD_FILL = PatternFill("solid", fgColor="E2EFDA")
BAD_FILL = PatternFill("solid", fgColor="FCE4E4")
HELPER_FONT = Font(name=FONT_NAME, size=9, color="999999")
HELPER_FILL = PatternFill("solid", fgColor="F2F2F2")
BODY_FONT = Font(name=FONT_NAME, size=10)
BOLD = Font(name=FONT_NAME, size=10, bold=True)

wb = load_workbook("stage2.xlsx")
LAST_VEH = len(veh) + 1
MANUFACTURERS = list(veh["Markes_Anzeige"].value_counts(dropna=True).index)


def style_header_row(ws, row, ncols, start_col=1):
    for c in range(start_col, start_col + ncols):
        cell = ws.cell(row=row, column=c)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def autosize(ws, widths):
    for col, w in widths.items():
        ws.column_dimensions[col].width = w


def title_block(ws, title, subtitle, merge_to="I"):
    ws["B2"] = title
    ws["B2"].font = TITLE_FONT
    ws["B3"] = subtitle
    ws["B3"].font = SUBTITLE_FONT
    ws.merge_cells(f"B3:{merge_to}3")


# ================= Dashboard_Efficiency =================
ws = wb.create_sheet("Dashboard_Efficiency")
title_block(ws, "Efficient Vehicles (Effiziente Fahrzeuge)",
             "Proxy: powertrain type (electric / hybrid / plug-in hybrid) \u2014 see limitation below")

ws.cell(row=5, column=2,
         value=('Important limitation: CO2 emissions (CO\u2082-Emissionen), the actual efficiency '
                'figure the task brief points to, is 0% populated \u2014 that field is only '
                'available on each vehicle\'s own detail page, which the current scraper does not '
                'reach. As a documented substitute, "efficient" is defined here by powertrain: '
                'electric, hybrid and plug-in hybrid vehicles. This is an assumption, not a '
                'measured efficiency value.')).font = NOTE_FONT
ws.cell(row=5, column=2).fill = NOTE_FILL
ws.cell(row=5, column=2).alignment = Alignment(wrap_text=True, vertical="top")
ws.merge_cells("B5:I5")
ws.row_dimensions[5].height = 60

# Column B carries a bilingual display label; the raw German value that COUNTIF
# actually matches on sits in a helper column (D for fuel, F for vehicle class),
# written in white 8pt so it does not show on the sheet.
HELPER_HIDDEN = Font(name=FONT_NAME, size=8, color="FFFFFF")

SUM_ROW = 9
ws.cell(row=SUM_ROW - 1, column=2, value="Summary").font = SECTION_FONT
ws.cell(row=SUM_ROW, column=2, value="Total vehicles").font = BODY_FONT
ws.cell(row=SUM_ROW, column=5, value=f'=COUNTA(Data_Vehicles!$A$2:$A${LAST_VEH})').font = BOLD
ws.cell(row=SUM_ROW + 1, column=2,
         value="Of which electrified (electric / hybrid / plug-in hybrid)").font = BODY_FONT
ws.cell(row=SUM_ROW + 1, column=5, value=f'=SUM(Data_Vehicles!$M$2:$M${LAST_VEH})').font = BOLD
ws.cell(row=SUM_ROW + 2, column=2, value="Share electrified").font = BODY_FONT
ws.cell(row=SUM_ROW + 2, column=5, value=f'=E{SUM_ROW + 1}/E{SUM_ROW}').font = BOLD
ws.cell(row=SUM_ROW + 2, column=5).number_format = "0.0%"

FUEL_HDR = SUM_ROW + 5
ws.cell(row=FUEL_HDR - 1, column=2,
         value="Breakdown by fuel type (Kraftstoffart)").font = SECTION_FONT
ws.cell(row=FUEL_HDR, column=2, value="Fuel type (Kraftstoffart)")
ws.cell(row=FUEL_HDR, column=5, value="Vehicles")
ws.cell(row=FUEL_HDR, column=6, value="Share")
for c in (2, 5, 6):
    ws.cell(row=FUEL_HDR, column=c).font = HEADER_FONT
    ws.cell(row=FUEL_HDR, column=c).fill = HEADER_FILL

fuel_types = [("Petrol (Benzin)", "Benzin"),
              ("Diesel", "Diesel"),
              ("Hybrid", "Hybrid"),
              ("Plug-in hybrid", "Plug-in-Hybrid"),
              ("Electric (Elektro)", "Elektro"),
              ("Gas (LPG/CNG)", "Gas (LPG/CNG)"),
              ("Unknown (Unbekannt)", "Unbekannt")]
for i, (label, raw) in enumerate(fuel_types):
    r = FUEL_HDR + 1 + i
    ws.cell(row=r, column=2, value=label).font = BODY_FONT
    ws.cell(row=r, column=4, value=raw).font = HELPER_HIDDEN
    ws.cell(row=r, column=5,
             value=f'=COUNTIF(Data_Vehicles!$L$2:$L${LAST_VEH},$D{r})').font = BODY_FONT
    ws.cell(row=r, column=6, value=f'=E{r}/$E${SUM_ROW}').font = BODY_FONT
    ws.cell(row=r, column=6).number_format = "0.0%"
    if raw in ("Hybrid", "Plug-in-Hybrid", "Elektro"):
        for c in (2, 5, 6):
            ws.cell(row=r, column=c).fill = GOOD_FILL

CLASS_HDR = FUEL_HDR + len(fuel_types) + 3
ws.cell(row=CLASS_HDR - 1, column=2,
         value="Electrification share by vehicle class").font = SECTION_FONT
for i, h in enumerate(["Vehicle class (Fahrzeugklasse)", "Total", "Electrified", "Share"],
                      start=2):
    ws.cell(row=CLASS_HDR, column=i, value=h)
style_header_row(ws, CLASS_HDR, 4, start_col=2)

classes = [("Passenger cars (PKW)", "PKW"),
           ("Motorcycles (Motorrad)", "Motorrad"),
           ("Recreational (Freizeitfahrzeuge)", "Freizeitfahrzeuge"),
           ("Trucks (LKW)", "LKW"),
           ("Other (Andere)", "Andere")]
for i, (label, raw) in enumerate(classes):
    r = CLASS_HDR + 1 + i
    ws.cell(row=r, column=2, value=label).font = BODY_FONT
    ws.cell(row=r, column=6, value=raw).font = HELPER_HIDDEN
    ws.cell(row=r, column=3,
             value=f'=COUNTIF(Data_Vehicles!$E$2:$E${LAST_VEH},$F{r})').font = BODY_FONT
    ws.cell(row=r, column=4,
             value=f'=COUNTIFS(Data_Vehicles!$E$2:$E${LAST_VEH},$F{r},'
                   f'Data_Vehicles!$M$2:$M${LAST_VEH},1)').font = BODY_FONT
    ws.cell(row=r, column=5, value=f'=IF(C{r}=0,0,D{r}/C{r})').font = BODY_FONT
    ws.cell(row=r, column=5).number_format = "0.0%"

TIP_ROW = CLASS_HDR + 7
ws.cell(row=TIP_ROW, column=2,
         value=('Tip: to see every electrified vehicle individually, filter the '
                '"Is_Electrified" column in the Data_Vehicles sheet for the value 1.')
         ).font = NOTE_FONT
ws.merge_cells(start_row=TIP_ROW, start_column=2, end_row=TIP_ROW, end_column=7)

autosize(ws, {"A": 3, "B": 40, "C": 12, "D": 14, "F": 12, "G": 10})

# ================= Dashboard_Manufacturers =================
ws = wb.create_sheet("Dashboard_Manufacturers")
title_block(ws, "Highest and Lowest Manufacturers (St\u00e4rkste und schw\u00e4chste Hersteller)",
             "By number of listed vehicles, with each manufacturer's top-selling category")

ws.cell(row=5, column=2,
         value=('Scope: "Manufacturer" (Markes) here covers only manufacturers from the five '
                'countries named in the task brief (Germany, Italy, Korea, Japan, France) \u2014 '
                'the same population as the country classification in Task 2. Vehicles from '
                'manufacturers outside these five (e.g. Tesla, Jeep, Harley-Davidson, Land Rover) '
                'are not included. Note: "Citro\u00ebn" and "Citroen" appeared as two spellings in '
                'the raw data and were merged into one row.')).font = NOTE_FONT
ws.cell(row=5, column=2).fill = NOTE_FILL
ws.cell(row=5, column=2).alignment = Alignment(wrap_text=True, vertical="top")
ws.merge_cells("B5:I5")
ws.row_dimensions[5].height = 61.5

TABLE_HDR = 9
ws.cell(row=TABLE_HDR - 1, column=2, value="All manufacturers \u2014 vehicle count and top category").font = SECTION_FONT
headers = ["Manufacturer (Markes)", "Total_Vehicles", "PKW", "Motorrad", "Freizeitfahrzeuge",
           "LKW", "Andere", "Top_Category", "Rank_Helper"]
for i, h in enumerate(headers, start=2):
    ws.cell(row=TABLE_HDR, column=i, value=h)
style_header_row(ws, TABLE_HDR, len(headers), start_col=2)

classes_keys = ["PKW", "Motorrad", "Freizeitfahrzeuge", "LKW", "Andere"]
first_row = TABLE_HDR + 1
last_row = TABLE_HDR + len(MANUFACTURERS)

for i, mk in enumerate(MANUFACTURERS):
    r = TABLE_HDR + 1 + i
    ws.cell(row=r, column=2, value=mk).font = BODY_FONT
    ws.cell(row=r, column=3, value=f'=COUNTIF(Data_Vehicles!$C$2:$C${LAST_VEH},$B{r})').font = BOLD
    for j, cls in enumerate(classes_keys):
        col = 4 + j
        cl = get_column_letter(col)
        ws.cell(row=r, column=col,
                 value=f'=COUNTIFS(Data_Vehicles!$C$2:$C${LAST_VEH},$B{r},'
                       f'Data_Vehicles!$E$2:$E${LAST_VEH},{cl}${TABLE_HDR})').font = BODY_FONT
    # MAX finds the biggest of the 5 category counts; MATCH finds its position;
    # INDEX looks up the category name sitting at that position.
    ws.cell(row=r, column=9,
             value=f'=INDEX($D${TABLE_HDR}:$H${TABLE_HDR},MATCH(MAX(D{r}:H{r}),D{r}:H{r},0))').font = BODY_FONT
    ws.cell(row=r, column=10, value=f'=C{r}+ROW()/100000000').font = HELPER_FONT
    ws.cell(row=r, column=10).fill = HELPER_FILL

rank_rng = f"$J${first_row}:$J${last_row}"

RANK_HDR = last_row + 3
ws.cell(row=RANK_HDR, column=2, value="TOP 5 manufacturers").font = SECTION_FONT
rank_headers = ["Rank", "Rank_Helper", "Manufacturer", "Total_Vehicles", "Top_Category"]
for i, h in enumerate(rank_headers, start=2):
    ws.cell(row=RANK_HDR + 1, column=i, value=h)
style_header_row(ws, RANK_HDR + 1, len(rank_headers), start_col=2)


def rank_rows(hdr, func, fill):
    for i in range(5):
        r = hdr + 1 + i
        ws.cell(row=r, column=2, value=i + 1).font = BODY_FONT
        ws.cell(row=r, column=3, value=f'={func}({rank_rng},B{r})').font = HELPER_FONT
        ws.cell(row=r, column=4,
                 value=f'=INDEX($B${first_row}:$B${last_row},MATCH($C{r},{rank_rng},0))').font = BODY_FONT
        ws.cell(row=r, column=5,
                 value=f'=INDEX($C${first_row}:$C${last_row},MATCH($C{r},{rank_rng},0))').font = BOLD
        ws.cell(row=r, column=6,
                 value=f'=INDEX($I${first_row}:$I${last_row},MATCH($C{r},{rank_rng},0))').font = BODY_FONT
        ws.cell(row=r, column=5).fill = fill


rank_rows(RANK_HDR + 1, "LARGE", GOOD_FILL)

BOT_HDR = RANK_HDR + 9
ws.cell(row=BOT_HDR, column=2, value="BOTTOM 5 manufacturers").font = SECTION_FONT
for i, h in enumerate(rank_headers, start=2):
    ws.cell(row=BOT_HDR + 1, column=i, value=h)
style_header_row(ws, BOT_HDR + 1, len(rank_headers), start_col=2)
rank_rows(BOT_HDR + 1, "SMALL", BAD_FILL)

autosize(ws, {"A": 3, "B": 22, "C": 16, "D": 10, "E": 12, "F": 18, "G": 8, "H": 10,
               "I": 20, "J": 14})

# thousands separator on every vehicle-count column
for r in range(first_row, last_row + 1):
    for c in range(3, 9):
        ws.cell(row=r, column=c).number_format = "#,##0"
for hdr in (RANK_HDR + 1, BOT_HDR + 1):
    for i in range(5):
        ws.cell(row=hdr + 1 + i, column=5).number_format = "#,##0"

wb.save("stage3.xlsx")
print("Stage 3 saved. Manufacturers:", len(MANUFACTURERS))