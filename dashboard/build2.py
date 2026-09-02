"""
build2.py
Adds Dashboard_Vendors (Top/Bottom 10 dealers) and Dashboard_Deals
(best/worst 10 offers). Both use LARGE/SMALL + INDEX/MATCH against the
helper columns already built in build1.py.
"""
import pickle
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill, Alignment

with open("prepared.pkl", "rb") as f:
    data = pickle.load(f)
veh = data["veh"]
vend = data["vend"]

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
BODY_FONT = Font(name=FONT_NAME, size=10)
BOLD = Font(name=FONT_NAME, size=10, bold=True)

wb = load_workbook("stage1.xlsx")
LAST_VEH = len(veh) + 1     # last row number in Data_Vehicles (header + 6586 rows)
LAST_VEND = len(vend) + 1   # last row number in Data_Vendors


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


# ================= Dashboard_Vendors =================
ws = wb.create_sheet("Dashboard_Vendors")
title_block(ws, "Top and Bottom Vendors (Top- und Schlusslicht-Händler)",
             "Ranked by number of listed vehicles (Anzahl der Fahrzeuge)")

ws.cell(row=5, column=2,
         value=('Note: 529 of 6,888 dealers (7.7%) have no recorded value for vehicle count and '
                'are excluded here. Several dealers have a value of 0 — the "Bottom 10" table '
                'lists ten of them; the total number of 0-vehicle dealers is shown to the '
                'right.')).font = NOTE_FONT
ws.cell(row=5, column=2).fill = NOTE_FILL
ws.cell(row=5, column=2).alignment = Alignment(wrap_text=True, vertical="top")
ws.merge_cells("B5:E5")
ws.row_dimensions[5].height = 55
ws.cell(row=5, column=6, value="Dealers with 0 vehicles:").font = BODY_FONT
ws.cell(row=5, column=7, value=f'=COUNTIF(Data_Vendors!$E$2:$E${LAST_VEND},0)').font = BOLD

headers = ["Rank", "Rank_Helper", "Dealer_ID", "Dealer_Name", "City", "Vehicle_Count"]
rng = f"Data_Vendors!$F$2:$F${LAST_VEND}"


def vendor_rows(hdr_row, func):
    for i in range(10):
        r = hdr_row + 1 + i
        ws.cell(row=r, column=2, value=i + 1).font = BODY_FONT
        # Step 1: find the k-th largest/smallest value in the helper column
        ws.cell(row=r, column=3, value=f'={func}({rng},B{r})').font = HELPER_FONT
        # Step 2 + 3: find where that value sits, then look up each column at that position
        for col, src in [(4, "A"), (5, "B"), (6, "C"), (7, "E")]:
            ws.cell(row=r, column=col,
                     value=f'=INDEX(Data_Vendors!${src}$2:${src}${LAST_VEND},MATCH($C{r},{rng},0))'
                     ).font = BOLD if col == 7 else BODY_FONT
        ws.cell(row=r, column=7).number_format = "#,##0"


TOP_HDR = 8
ws.cell(row=TOP_HDR - 1, column=2, value="Top 10 dealers (most vehicles)").font = SECTION_FONT
for i, h in enumerate(headers, start=2):
    ws.cell(row=TOP_HDR, column=i, value=h)
style_header_row(ws, TOP_HDR, len(headers), start_col=2)
vendor_rows(TOP_HDR, "LARGE")

BOT_HDR = TOP_HDR + 13
ws.cell(row=BOT_HDR - 1, column=2, value="Bottom 10 dealers (fewest vehicles)").font = SECTION_FONT
for i, h in enumerate(headers, start=2):
    ws.cell(row=BOT_HDR, column=i, value=h)
style_header_row(ws, BOT_HDR, len(headers), start_col=2)
vendor_rows(BOT_HDR, "SMALL")

autosize(ws, {"A": 3, "B": 8, "C": 14, "D": 14, "E": 34, "F": 22, "G": 16})

# ================= Dashboard_Deals =================
ws = wb.create_sheet("Dashboard_Deals")
title_block(ws, "Best and Worst Deals (Beste und schlechteste Angebote)",
             "Metric: price per kW of power — lower is better value. Passenger cars (PKW) only.")

ws.cell(row=5, column=2,
         value=('Method: "deal" is defined here as price per kW of engine power, within the PKW '
                '(passenger car) class only — the task brief gives no formula. Other classes '
                '(trucks, motorcycles, campers) are excluded because price per kW is not '
                'comparable across them. Net (excl. VAT) prices are grossed up by 19% first, '
                'so they are not treated as artificially cheap. Mileage and age are shown for '
                'context but do not affect the rank.')).font = NOTE_FONT
ws.cell(row=5, column=2).fill = NOTE_FILL
ws.cell(row=5, column=2).alignment = Alignment(wrap_text=True, vertical="top")
ws.merge_cells("B5:J5")
ws.row_dimensions[5].height = 55

headers = ["Rank", "Rank_Helper", "Dealer", "Vehicle", "Price_EUR", "Power_kW",
           "Price_per_kW", "Age_Years", "Mileage_km"]
rngd = f"Data_Vehicles!$U$2:$U${LAST_VEH}"


def deal_rows(hdr_row, func, fill):
    for i in range(10):
        r = hdr_row + 1 + i
        ws.cell(row=r, column=2, value=i + 1).font = BODY_FONT
        ws.cell(row=r, column=3, value=f'={func}({rngd},B{r})').font = HELPER_FONT
        for col, src in [(4, "B"), (5, "G"), (6, "R"), (7, "O"), (8, "T"), (9, "I"), (10, "J")]:
            ws.cell(row=r, column=col,
                     value=f'=INDEX(Data_Vehicles!${src}$2:${src}${LAST_VEH},MATCH($C{r},{rngd},0))'
                     ).font = BOLD if col == 8 else BODY_FONT
        for col, fmt in [(6, '#,##0" €"'), (7, '#,##0" kW"'),
                         (8, '#,##0.00" €/kW"'), (9, "0.0"),
                         (10, '#,##0" km"')]:
            ws.cell(row=r, column=col).number_format = fmt
        ws.cell(row=r, column=8).fill = fill


BEST_HDR = 9
ws.cell(row=BEST_HDR - 1, column=2, value="Top 10 best deals (lowest price per kW)").font = SECTION_FONT
for i, h in enumerate(headers, start=2):
    ws.cell(row=BEST_HDR, column=i, value=h)
style_header_row(ws, BEST_HDR, len(headers), start_col=2)
deal_rows(BEST_HDR, "SMALL", GOOD_FILL)

WORST_HDR = BEST_HDR + 13
ws.cell(row=WORST_HDR - 1, column=2, value="Top 10 worst deals (highest price per kW)").font = SECTION_FONT
for i, h in enumerate(headers, start=2):
    ws.cell(row=WORST_HDR, column=i, value=h)
style_header_row(ws, WORST_HDR, len(headers), start_col=2)
deal_rows(WORST_HDR, "LARGE", BAD_FILL)

obs = ws.cell(row=WORST_HDR + 12, column=2,
              value=('Observation: the "worst deals" list is dominated by classic and collector '
                     'vehicles. This is not a data error \u2014 it is a genuine limitation of the '
                     'price-per-kW metric, which does not account for rarity or collector value.'))
obs.font = NOTE_FONT

autosize(ws, {"A": 3, "B": 8, "C": 14, "D": 26, "E": 42, "F": 14, "G": 12, "H": 16, "I": 12, "J": 14})

wb.save("stage2.xlsx")
print("Stage 2 saved.")