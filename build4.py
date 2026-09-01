"""
build4.py
Adds Assumptions_Notes (every documented decision from tonight), 7 charts
across the 4 dashboard sheets, number formatting, sets final sheet order,
and saves as the real deliverable filename.

Chart colors are explicitly set (not left to a style reference) so the
file looks identical no matter which program opens it - Excel, Google
Sheets, and LibreOffice each pick different defaults otherwise.
"""
from openpyxl import load_workbook
from openpyxl.chart import BarChart, PieChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.chart.marker import DataPoint
from openpyxl.drawing.line import LineProperties
from openpyxl.styles import Font, Alignment

FONT_NAME = "Arial"
TITLE_FONT = Font(name=FONT_NAME, bold=True, size=14, color="1F4E78")
SUBTITLE_FONT = Font(name=FONT_NAME, italic=True, size=10, color="666666")
BODY_FONT = Font(name=FONT_NAME, size=10)
BOLD = Font(name=FONT_NAME, size=10, bold=True)


def color_series(series, hex_color):
    """Bakes an explicit color into a chart series - matches the sent file
    exactly, regardless of which program opens it."""
    series.graphicalProperties = GraphicalProperties(solidFill=hex_color)
    series.graphicalProperties.ln = LineProperties(solidFill="000000", w=0)


wb = load_workbook("stage3.xlsx")

# ================= Assumptions_Notes =================
ws = wb.create_sheet("Assumptions_Notes")
ws["B2"] = "Assumptions, Method and Known Data Gaps"
ws["B2"].font = TITLE_FONT
ws["B3"] = "Every decision the task brief does not specify is documented here."
ws["B3"].font = SUBTITLE_FONT
ws.merge_cells("B3:F3")

items = [
    ("Price: net vs. gross figures",
     '961 of 6,586 vehicles (14.6%) are listed with a net price (excluding VAT), marked "(Netto)" '
     'in the raw text. For the deal ranking these were grossed up by a factor of 1.19 to a '
     'gross-equivalent value (Comparable_Price_EUR), so net-listed vehicles are not treated as '
     'artificially cheaper. The originally listed price is preserved unchanged in Price_EUR.'),
    ("Definition of \"best / worst deal\"",
     'The task brief gives no formula. Metric used: price per kW of power (Comparable_Price_EUR '
     '÷ Power_kW), calculated only within the passenger-car (PKW) class, since this figure is not '
     'meaningfully comparable across vehicle classes (e.g. a truck vs. a motorcycle). Mileage and '
     'age are displayed for context but do not enter the ranking — a weighted combination of '
     'price, power, mileage and age was possible but would have required a further weighting '
     'assumption that is hard to justify.'),
    ("Definition of \"efficient vehicle\"",
     'CO2 emissions (the actual efficiency metric) is 0% populated, because that field is only '
     'available on each vehicle\'s own detail page, which the current scraper does not reach. As '
     'a documented substitute, powertrain type is used: electric, hybrid and plug-in hybrid '
     'vehicles count as "efficient" (7.3% of the fleet). This is an assumption, not a measured '
     'consumption figure.'),
    ("Scope of the manufacturer ranking",
     'The task brief only defines "Markes" in the context of the five-country classification '
     '(Germany, Italy, Korea, Japan, France). Dashboard_Manufacturers uses the same population as '
     'Task 2: 1,061 vehicles (16.1%) from manufacturers outside those five countries (e.g. Tesla, '
     'Jeep, Harley-Davidson, Land Rover, KTM) are not included, since the brief\'s data model gives '
     'them no Markes value.'),
    ("Correction: brand matching used word boundaries",
     'The original classification matched brand names as plain substrings, which produced false '
     'positives inside longer words — e.g. "MAN" matched inside "Niesmann" and "Manuell", "Iveco" '
     'matched inside the BMW feature name "LiveCockpit" (putting five German BMWs into the Italian '
     'bucket), and "Audi" matched inside "Audio". Matching now requires the brand to stand as its '
     'own word. 44 rows were corrected.'),
    ("Correction: \"Citroën\" vs. \"Citroen\"",
     'Vehicles were recorded partly as "Citroën" and partly as "Citroen" — the same manufacturer, '
     'two spellings. Both were merged for the manufacturer ranking so the count is not '
     'artificially split.'),
    ("Model field is derived, not scraped",
     'mobile.de does not publish a separate structured model field on the listing card. Model is '
     'therefore derived by removing the manufacturer name from the listing title and trimming '
     'trailing equipment/marketing text. It is populated for 5,513 of 6,586 vehicles (83.7%) and '
     'should be read as a best-effort derived value.'),
    ('"Top / bottom 10 dealers"  missing and zero values',
     '529 of 6,888 dealers (7.7%) have no recorded vehicle count and are excluded. Several dealers '
     'have a value of 0 (see the counter on Dashboard_Vendors); the "Bottom 10" table shows ten of '
     'them in data order, not as uniquely worst-performing dealers.'),
    ("Known cap: roughly 20 vehicles per category",
     'From the scraping phase: categories with more than roughly 20 actual vehicles were capped at '
     'about 20 during collection (the pagination mechanism was not fully resolved). Vehicle counts '
     'are therefore a reliable lower bound, not a guaranteed total, wherever the real number '
     'exceeds ~20.'),
    ("Fields missing from the vehicle detail (VIP) page",
     'CO2 emissions, number of seats, transmission, emission class, colour, series, trim level, '
     'engine displacement, number of doors, number of previous owners, vehicle condition and the '
     'entire financing block are empty for all vehicles. These require opening each individual '
     'vehicle detail page, which was investigated but not completed within the project timeframe.'),
    ("Country of origin — 1,061 vehicles without a country",
     '16.1% of classified vehicles have no country value, because their manufacturer falls outside '
     'the five countries named in the task brief (e.g. USA, UK, Austria, Netherlands, Slovenia) or '
     'no manufacturer could be identified in the listing title (e.g. agricultural trailers with no '
     'brand given). This is a deliberate decision, not an estimated assignment — the brief names no '
     'catch-all for this case.'),
    ("Why full vehicle detail (VIP) page scraping was not completed",
     "Two related scope decisions sit behind the gaps described above, and both trace back to the "
     "same constraint: reliably scraping mobile.de at scale takes real time, and the site's own "
     "behaviour made that harder. The deep pass (which reads individual vehicle listings, not just "
     "a dealer's summary count) was run on a sample of 484 dealers out of 6,888, not the full "
     "directory  each deep-scraped dealer requires more time per page and more interaction with "
     "the site than the lightweight pass used for every other dealer, and more interaction meant "
     "more exposure to the site's own instability. While scraping, mobile.de was observed "
     "firsthand to be unreliable or unreachable for extended stretches at times for roughly half a "
     "day within the working window  which lines up with the cluster of navigation failures "
     "recorded during the full run. Running the deep pass across all 6,888 dealers under these "
     "conditions would have meant a substantially longer, less reliable run, so a representative "
     "sample was used instead, with rare vehicle categories (motorcycle, camper, heavy-goods) "
     "deliberately force-included so the sample would not miss entire vehicle types by chance.\n\n"
     "The same underlying issue — site reliability and the time cost of interactive scraping  is "
     "also why the vehicle detail (VIP) page fields (CO2 emissions and the other fields listed "
     "above) were not completed. Reaching each vehicle's own page requires three values together: "
     "the vehicle's listing ID, its category code, and the dealer's internal customer ID. The "
     "first two were successfully read directly from the page without needing to click anything, "
     "but the third could not be reliably captured within the project's timeframe, despite "
     "multiple approaches being tried  reading the page's embedded data at different points after "
     "load, inspecting background network requests, and checking the page's structured data. "
     "Combined with the intermittent site downtime observed during testing, committing to a full "
     "overnight run before resolving this would have risked an unreliable result, so the fields "
     "were left blank and documented rather than filled in from a partial or unverified scrape."),
]

r = 6
for title, body in items:
    ws.cell(row=r, column=2, value=title).font = BOLD
    r += 1
    cell = ws.cell(row=r, column=2, value=body)
    cell.font = BODY_FONT
    cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=8)
    ws.row_dimensions[r].height = max(30, 13 * (len(body) // 100 + 1))
    r += 2

ws.column_dimensions["A"].width = 3
ws.column_dimensions["B"].width = 100

# ================= Charts =================

ws = wb["Dashboard_Vendors"]
chart = BarChart()
chart.type = "col"
chart.title = "Top 10 Dealers by Vehicle Count"
chart.y_axis.title = "Vehicles"
chart.style = 10
data = Reference(ws, min_col=7, min_row=8, max_row=18)
cats = Reference(ws, min_col=5, min_row=9, max_row=18)
chart.add_data(data, titles_from_data=True)
chart.set_categories(cats)
color_series(chart.series[0], "4F81BD")
chart.x_axis.title = "Dealer"
chart.x_axis.tickLblPos = "nextTo"
chart.legend = None
ws.add_chart(chart, "I8")

ws = wb["Dashboard_Deals"]
best_chart = BarChart()
best_chart.type = "col"
best_chart.title = "Best 10 Deals (lowest price per kW)"
best_chart.y_axis.title = "EUR per kW"
best_chart.style = 10
data = Reference(ws, min_col=8, min_row=9, max_row=19)
cats = Reference(ws, min_col=2, min_row=10, max_row=19)
best_chart.add_data(data, titles_from_data=True)
best_chart.set_categories(cats)
color_series(best_chart.series[0], "4F81BD")
best_chart.x_axis.title = "Rank"
best_chart.x_axis.tickLblPos = "nextTo"
best_chart.legend = None
ws.add_chart(best_chart, "L9")

worst_chart = BarChart()
worst_chart.type = "col"
worst_chart.title = "Worst 10 Deals (highest price per kW)"
worst_chart.y_axis.title = "EUR per kW"
worst_chart.style = 10
data = Reference(ws, min_col=8, min_row=22, max_row=32)
cats = Reference(ws, min_col=2, min_row=23, max_row=32)
worst_chart.add_data(data, titles_from_data=True)
worst_chart.set_categories(cats)
color_series(worst_chart.series[0], "4F81BD")
worst_chart.x_axis.title = "Rank"
worst_chart.x_axis.tickLblPos = "nextTo"
worst_chart.legend = None
ws.add_chart(worst_chart, "L23")

ws = wb["Dashboard_Efficiency"]
pie = PieChart()
pie.title = "Fleet by Fuel Type"
pie.style = 10
data = Reference(ws, min_col=5, min_row=14, max_row=21)
cats = Reference(ws, min_col=2, min_row=15, max_row=21)
pie.add_data(data, titles_from_data=True)
pie.set_categories(cats)
PIE_COLORS = ["4672A8", "AB4744", "8AA64F", "725990", "4299B0", "DC853E", "93A9CE"]
pie.series[0].data_points = [
    DataPoint(idx=i, spPr=GraphicalProperties(solidFill=c))
    for i, c in enumerate(PIE_COLORS)
]
pie.dataLabels = DataLabelList()
pie.dataLabels.showPercent = True
ws.add_chart(pie, "I6")

bar = BarChart()
bar.type = "col"
bar.grouping = "clustered"
bar.title = "Electrification by Vehicle Class"
bar.y_axis.title = "Vehicles"
bar.style = 10
data = Reference(ws, min_col=3, min_row=24, max_col=4, max_row=29)
cats = Reference(ws, min_col=2, min_row=25, max_row=29)
bar.add_data(data, titles_from_data=True)
bar.set_categories(cats)
color_series(bar.series[0], "4F81BD")
color_series(bar.series[1], "C0504D")
bar.x_axis.tickLblPos = "nextTo"
ws.add_chart(bar, "I25")

ws = wb["Dashboard_Manufacturers"]
top_chart = BarChart()
top_chart.type = "bar"
top_chart.title = "Top 5 Manufacturers by Vehicle Count"
top_chart.style = 10
data = Reference(ws, min_col=5, min_row=57, max_row=62)
cats = Reference(ws, min_col=4, min_row=58, max_row=62)
top_chart.add_data(data, titles_from_data=True)
top_chart.set_categories(cats)
color_series(top_chart.series[0], "4F81BD")
top_chart.x_axis.title = "Vehicles"
top_chart.x_axis.tickLblPos = "nextTo"
top_chart.legend = None
ws.add_chart(top_chart, "H56")

bot_chart = BarChart()
bot_chart.type = "bar"
bot_chart.title = "Bottom 5 Manufacturers by Vehicle Count"
bot_chart.style = 10
data = Reference(ws, min_col=5, min_row=66, max_row=71)
cats = Reference(ws, min_col=4, min_row=67, max_row=71)
bot_chart.add_data(data, titles_from_data=True)
bot_chart.set_categories(cats)
color_series(bot_chart.series[0], "4F81BD")
bot_chart.x_axis.title = "Vehicles"
bot_chart.x_axis.tickLblPos = "nextTo"
bot_chart.legend = None
ws.add_chart(bot_chart, "H65")

# ---- force both axes to be drawn ----
# openpyxl omits the "delete" attribute; Excel then hides the axis and all
# its labels. LibreOffice ignores this, which is why it only shows in Excel.
for w in wb.worksheets:
    for ch in w._charts:
        if hasattr(ch, "x_axis"):
            ch.x_axis.delete = False
        if hasattr(ch, "y_axis"):
            ch.y_axis.delete = False
            ch.y_axis.tickLblPos = "nextTo"

# ================= Final sheet order =================
order = ["Overview", "Dashboard_Vendors", "Dashboard_Deals", "Dashboard_Efficiency",
         "Dashboard_Manufacturers", "Assumptions_Notes", "Data_Vehicles", "Data_Vendors"]
wb._sheets = [wb[name] for name in order]
for w in wb.worksheets:
    w.sheet_view.showGridLines = False

wb.save("Alphabots_Task3_Dashboard.xlsx")
print("Final workbook saved: Alphabots_Task3_Dashboard.xlsx")
print("Sheets:", wb.sheetnames)