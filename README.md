# mobile.de scraping and dashboard — Alphabots case study

Scrapes the mobile.de dealer directory for Nordrhein-Westfalen, classifies the
vehicles, and builds an Excel dashboard from the result. Covers the three tasks
in the assignment: data collection, preprocessing/classification, and dashboard.

If you only read three files: `Scrape_dealers.py` for the scraping approach,
`Consolidate_dealers.py` for the data cleaning, and `split_make_model.py` for a
real classification bug caught by inspecting the output.

## Setup

```
python3 -m venv venv
source venv/bin/activate
pip install patchright pandas openpyxl
patchright install chrome
```

`patchright` rather than plain Playwright is deliberate — mobile.de sits behind
Akamai bot detection, which blocks ordinary automated browsers and plain HTTP
clients outright. The scrapers also run non-headless, since headless mode
silently breaks the click-based interactions some pages need.

## Task 1 — data collection

| Script | Purpose |
|---|---|
| `Scrape_dealers.py` | Walks the NRW regional directory. Rather than parsing HTML, it listens for the page's own background API call and saves the JSON it returns. |
| `Consolidate_dealers.py` | Merges the 198 page dumps, deduplicates by dealer ID, filters out non-NRW dealers, assigns Händler IDs from C0000001. |
| `scrape_dealer_contacts.py` | Main scraper. One visit per dealer: phone number and vehicle count for every dealer, plus full vehicle listings for a sample. |
| `scrape_about_us.py` | Second phone, mobile, fax and email from the "About Us" modal. |
| `scrape_vehicles.py` | Vehicle cards from dealer profile pages — title, price, registration, mileage, power, fuel type. |
| `retry_failed_dealers.py` | Retry pass over dealers that failed during a run. |
| `build_must_include.py` | Forces rare vehicle categories (motorcycle, camper, heavy goods) into the deep-scrape sample so they aren't missed by chance. |
| `merge_task1.py` | Produces `task1_vendors.csv` and `task1_vehicles.csv`. |

Every scraper is resumable — it skips dealers whose output already exists, so an
interrupted run loses no completed work.

Result: 6,888 dealers after cleaning, 6,556 scraped for phone and vehicle count,
and 6,586 unique vehicles from a 484-dealer deep sample.

## Task 2 — classification

`classify_task2.py` assigns vehicle type (PKW / Motorrad / Freizeitfahrzeuge /
LKW / Andere) and manufacturer country, using the category lists from the
assignment.

`split_make_model.py` applies two corrections found by inspecting the output:

- Brand matching originally used plain substring search, so short names matched
  inside unrelated words — "MAN" inside "Niesmann", "Iveco" inside BMW's own
  "LiveCockpit" feature name, which had put five German BMWs in the Italian
  bucket. Now requires a word boundary. 44 rows corrected.
- Model is derived by stripping the manufacturer name and trailing marketing
  text from the listing title, since mobile.de publishes no separate model
  field. Populated for 83.7% of vehicles.

## Task 3 — dashboard

```
python3 prep_data.py
python3 build1.py
python3 build2.py
python3 build3.py
python3 build4.py
python3 build5.py
```

The order matters. Each build script opens the file the previous one saved
(`stage1.xlsx` → `stage2.xlsx` → `stage3.xlsx`), so they can't run
independently. Change something early and everything after it needs re-running.
`build5.py` must be last because `build4.py` rewrites the sheets it adds to.

| Script | Adds |
|---|---|
| `prep_data.py` | Parses price, power, age and fuel type into real numbers; merges the two spellings of Citroën. |
| `build1.py` | Overview plus the two cleaned data sheets the formulas read from. |
| `build2.py` | Top/bottom dealers, best/worst deals. |
| `build3.py` | Efficiency and manufacturer sheets. |
| `build4.py` | Assumptions sheet, seven charts, final sheet order. |
| `build5.py` | Raw unfiltered scraper output. |

Everything on the dashboard sheets is a live Excel formula against the data
sheets — `LARGE`/`SMALL` with `INDEX`/`MATCH`, `COUNTIF`/`COUNTIFS` — not values
written in by Python, so the numbers trace back through the workbook itself.

**Chart labels:** openpyxl writes charts as cell references without caching the
values. Excel usually fills that in on open, but not always, and when it doesn't
the axis labels come up blank. Opening the file and saving it once fixes it
permanently. LibreOffice renders it correctly either way, so the problem is
invisible there.

## What isn't complete

**Vehicle detail (VIP) page fields.** CO₂ emissions, seats, transmission,
emission class, colour, series, trim level, displacement, doors, previous owners
and the entire financing block are empty for every vehicle. These exist only on
each vehicle's own detail page, which needs three values together in the URL:
the listing ID, the category code, and the dealer's internal customer ID. The
first two read cleanly off the page; the third could not be captured reliably.

The scripts prefixed `recon_`, `find_`, `url_pattern_`, `minimal_url_`,
`try_alternatives`, `network_listen`, `id_compare`, `click_recon` and
`debug_two_bugs` are that investigation — reading embedded page data at
different points after load, inspecting background network requests, checking
structured data, and testing alternative URL formats. None gave a reliable
route. Rather than ship a partial or guessed scrape, the fields were left blank
and documented.

**Deep vehicle scraping covers 484 of 6,888 dealers.** Deep scraping needs real
browser interaction per dealer — roughly 15–90 seconds depending on how many
categories they list — which across the full directory would mean 100+ hours of
continuous runtime. Within the assignment window that wasn't feasible, so a
spread sample was used with rare categories force-included. Vehicle counts are a
reliable lower bound rather than a guaranteed total.

**Pagination cap.** Categories with more than roughly 20 vehicles were capped at
about 20 during collection; the pagination mechanism wasn't fully resolved.

**332 dealers have no phone or vehicle count** because they have no mobile.de
profile link anywhere in the source data — confirmed directly, not assumed.

The `check_*` scripts are the diagnostics used to verify these behaviours
against known ground truth rather than assuming them.

Every one of these decisions is also written up on the `Assumptions_Notes` sheet
inside the workbook, alongside the reasoning.
## Raw scrape output

The raw JSON the scrapers produced is included so every number can be traced
back to source: `raw_dealer_pages/` (198 directory API responses),
`raw_dealer_contacts/` (6,556 per-dealer files), `raw_vehicle_pages/` and
`raw_about_us/`. `debug/` holds screenshots captured when a page failed during
a run.
