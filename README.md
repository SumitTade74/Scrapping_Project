# Alphabots case study — Task 3 dashboard

This builds `Alphabots_Task3_Dashboard.xlsx` from the scraped data collected in
Tasks 1 and 2. The workbook has four dashboard sheets, a sheet documenting the
assumptions behind them, the cleaned data the dashboard formulas read from, and
the full unfiltered scraper output.

## Setup

```
python3 -m venv venv
source venv/bin/activate
pip install openpyxl pandas
```

## Running it

Two input files need to be in this folder:

- `task1_vendors.csv` — dealer list from Task 1
- `task2_vehicles_classified.csv` — vehicle list from Task 2, after classification

Then run, in this order:

```
python3 prep_data.py
python3 build1.py
python3 build2.py
python3 build3.py
python3 build4.py
python3 build5.py
```

The order matters. Each build script opens the file the previous one saved
(`stage1.xlsx` → `stage2.xlsx` → `stage3.xlsx`), so they can't be run on their
own. If you change something in an early script, everything after it has to be
run again. `build5.py` has to be last because `build4.py` rewrites the sheets it
adds to.

## What each script does

| Script | What it does |
|---|---|
| `prep_data.py` | Turns the raw CSV text into real numbers — price, power, age, fuel type. Also merges the two spellings of Citroën. |
| `build1.py` | Overview sheet plus the two cleaned data sheets the formulas read from. |
| `build2.py` | Top/bottom dealers and best/worst deals. |
| `build3.py` | Efficiency and manufacturer sheets. |
| `build4.py` | Assumptions sheet, all seven charts, final sheet order. |
| `build5.py` | Appends the raw unfiltered scraper output. |

Everything on the dashboard sheets is an Excel formula (`LARGE`/`SMALL` with
`INDEX`/`MATCH`, `COUNTIF`/`COUNTIFS`) pointing at the data sheets, not values
pasted in by Python. Changing a number in `Data_Vehicles` updates the
dashboards.

## A note on the charts

openpyxl writes charts as references to cells without storing the values
alongside them. Excel usually fills that in when it opens the file, but not
always, and when it doesn't the axis labels come up blank. Opening the finished
file and saving it once (no changes needed) fixes it for good.

LibreOffice doesn't have this problem, so a file can look fine there and still
open with missing labels in Excel.

## Assumptions

The task brief doesn't define "best deal" or "efficient vehicle", and some
fields couldn't be scraped. Rather than picking something and leaving it
implicit, every one of those decisions is written up on the `Assumptions_Notes`
sheet in the workbook, including what's missing and why.
EOFcd ~/Documents/My_Projects/Alphabots/

cat > README.md << 'EOF'
# Alphabots case study — Task 3 dashboard

This builds `Alphabots_Task3_Dashboard.xlsx` from the scraped data collected in
Tasks 1 and 2. The workbook has four dashboard sheets, a sheet documenting the
assumptions behind them, the cleaned data the dashboard formulas read from, and
the full unfiltered scraper output.

## Setup

```
python3 -m venv venv
source venv/bin/activate
pip install openpyxl pandas
```

## Running it

Two input files need to be in this folder:

- `task1_vendors.csv` — dealer list from Task 1
- `task2_vehicles_classified.csv` — vehicle list from Task 2, after classification

Then run, in this order:

```
python3 prep_data.py
python3 build1.py
python3 build2.py
python3 build3.py
python3 build4.py
python3 build5.py
```

The order matters. Each build script opens the file the previous one saved
(`stage1.xlsx` → `stage2.xlsx` → `stage3.xlsx`), so they can't be run on their
own. If you change something in an early script, everything after it has to be
run again. `build5.py` has to be last because `build4.py` rewrites the sheets it
adds to.

## What each script does

| Script | What it does |
|---|---|
| `prep_data.py` | Turns the raw CSV text into real numbers — price, power, age, fuel type. Also merges the two spellings of Citroën. |
| `build1.py` | Overview sheet plus the two cleaned data sheets the formulas read from. |
| `build2.py` | Top/bottom dealers and best/worst deals. |
| `build3.py` | Efficiency and manufacturer sheets. |
| `build4.py` | Assumptions sheet, all seven charts, final sheet order. |
| `build5.py` | Appends the raw unfiltered scraper output. |

Everything on the dashboard sheets is an Excel formula (`LARGE`/`SMALL` with
`INDEX`/`MATCH`, `COUNTIF`/`COUNTIFS`) pointing at the data sheets, not values
pasted in by Python. Changing a number in `Data_Vehicles` updates the
dashboards.

## A note on the charts

openpyxl writes charts as references to cells without storing the values
alongside them. Excel usually fills that in when it opens the file, but not
always, and when it doesn't the axis labels come up blank. Opening the finished
file and saving it once (no changes needed) fixes it for good.

LibreOffice doesn't have this problem, so a file can look fine there and still
open with missing labels in Excel.

## Assumptions

The task brief doesn't define "best deal" or "efficient vehicle", and some
fields couldn't be scraped. Rather than picking something and leaving it
implicit, every one of those decisions is written up on the `Assumptions_Notes`
sheet in the workbook, including what's missing and why.
