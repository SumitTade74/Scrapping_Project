"""
mobile.de vehicle listing scraper — Phase 2
---------------------------------------------
For each dealer in dealers_combined.csv, this visits their mobile.de
profile page and extracts:
  - contact info (phone number) from the page's ld+json script
  - every visible vehicle card: title, price, first registration,
    mileage, power, fuel type

It does NOT visit individual car "VIP" pages (that would be tens of
thousands of extra page loads for deeper spec fields like CO2, seats,
doors). This covers what's visible on each dealer's main listing page,
which is enough for the Task 3 dashboard (deal-scoring, efficiency,
top manufacturers).

Uses patchright (not plain playwright) and a visible browser, because
mobile.de's Akamai bot protection blocks standard headless automation
— this combination is what got past it during recon.

SETUP (if not already done):
    pip install patchright
    patchright install chrome

TEST FIRST:
    Leave TEST_MODE = True. This will only process the first 3 dealers
    so you can check the output before running the full 944.

    python scrape_vehicles.py

Once the output in raw_vehicle_pages/ looks right, set TEST_MODE = False.
"""

import asyncio
import csv
import json
import random
import re
from pathlib import Path
from urllib.parse import urlparse
from patchright.async_api import async_playwright

# ---------------- CONFIG ----------------

DEALERS_CSV = Path("dealers_combined.csv")
OUTPUT_DIR = Path("raw_vehicle_pages")
DEBUG_DIR = Path("debug_vehicles")
FAILED_LOG = Path("vehicle_scrape_failures.csv")

TEST_MODE = True     # True = only process TEST_SAMPLE_SIZE dealers. Set False for real run.
TEST_SAMPLE_SIZE = 30  # how many dealers to test with before the full run
MIN_DELAY = 2.0       # seconds between dealer page loads
MAX_DELAY = 4.0

OUTPUT_DIR.mkdir(exist_ok=True)
DEBUG_DIR.mkdir(exist_ok=True)

# Each field is matched independently, so a missing one (e.g. a trailer
# with no engine has no "kW" text) doesn't prevent the others from being
# extracted. Previously these were one combined pattern requiring every
# field to appear in sequence — too strict, and it silently discarded
# everything if even one piece was missing.
FIRST_REG_PATTERN = re.compile(r"EZ\s+(\d{1,2}/\d{4})")
MILEAGE_PATTERN = re.compile(r"([\d.,]+)\s*km\b")
POWER_PATTERN = re.compile(r"(\d+)\s*kW(?:\s*\((\d+)\s*HP\))?")
FUEL_KEYWORDS = [
    "Petrol", "Diesel", "Elektro", "Electric", "Hybrid", "Benzin",
    "Erdgas", "Autogas", "LPG", "CNG", "Wasserstoff", "Hydrogen",
    "Plug-in-Hybrid", "Plug-In-Hybrid",
]
FUEL_PATTERN = re.compile("|".join(re.escape(k) for k in FUEL_KEYWORDS), re.IGNORECASE)


def parse_spec_line(card_text: str) -> dict:
    reg = FIRST_REG_PATTERN.search(card_text)
    mileage = MILEAGE_PATTERN.search(card_text)
    power = POWER_PATTERN.search(card_text)
    fuel = FUEL_PATTERN.search(card_text)

    return {
        "first_registration": reg.group(1) if reg else None,
        "mileage_km": mileage.group(1).replace(".", "").replace(",", "") if mileage else None,
        "power_kw": power.group(1) if power else None,
        "power_hp": power.group(2) if (power and power.group(2)) else None,
        "fuel_type": fuel.group(0) if fuel else None,
    }


def extract_slug(homepage_url: str) -> str:
    if not homepage_url or "home.mobile.de" not in homepage_url:
        return ""
    return urlparse(homepage_url).path.strip("/")


async def discover_categories(page) -> list:
    # Opens the "+ filter" panel and reads every vehicle-category checkbox's
    # underlying value (e.g. "Car", "VanUpTo7500") directly from the page.
    # This adapts per-dealer automatically — no need to hardcode every
    # possible category code site-wide, and it only returns categories
    # this specific dealer actually has inventory in.
    try:
        await page.click(':text("filter")', timeout=4000)
        await page.wait_for_selector('input[type="checkbox"]', timeout=5000)
        categories = await page.evaluate("""
            () => {
                const inputs = Array.from(document.querySelectorAll('input[type="checkbox"]'));
                return inputs
                    .map(input => {
                        const label = input.closest('label');
                        return {
                            value: input.value,
                            label: label ? label.innerText.trim() : null,
                        };
                    })
                    .filter(c => c.value && c.label);
            }
        """)
        try:
            await page.keyboard.press("Escape")
            await asyncio.sleep(0.3)
        except Exception:
            pass
        return categories
    except Exception as e:
        print(f"  ! could not discover categories, defaulting to Car only: {e}")
        return []


async def extract_contact_info(page) -> dict:
    try:
        scripts = await page.eval_on_selector_all(
            'script[type="application/ld+json"]',
            "els => els.map(el => el.textContent)",
        )
        for raw in scripts:
            data = json.loads(raw)
            if data.get("@type") == "AutoDealer":
                return {
                    "telephone": data.get("telephone"),
                    "rating_value": data.get("aggregateRating", {}).get("ratingValue"),
                    "review_count": data.get("aggregateRating", {}).get("reviewCount"),
                }
    except Exception as e:
        print(f"  ! could not parse contact ld+json: {e}")
    return {"telephone": None, "rating_value": None, "review_count": None}


async def extract_vehicle_cards(page) -> tuple:
    # networkidle (used in scrape_dealer) only means network requests have
    # settled — it does NOT guarantee the page has finished rendering cards
    # into the DOM afterward. On dealers with more inventory (more JS work
    # to do), cards can still be rendering a moment after networkidle fires.
    # Explicitly wait for at least one card before concluding there are none.
    try:
        await page.wait_for_selector('[data-testid="price-label"]', timeout=12000)
    except Exception:
        # One retry: scroll down slightly to trigger any lazy-loading,
        # then wait once more before concluding there are genuinely none.
        try:
            await page.mouse.wheel(0, 800)
            await page.wait_for_selector('[data-testid="price-label"]', timeout=6000)
        except Exception:
            pass  # may genuinely be zero — cross-checked below against stated count

    # Card testids come in two shapes on mobile.de:
    #   "recommended-listing"   -> the single featured card at the top
    #   "listing-1", "listing-2", ... -> every other card, numbered
    # A simple "ends with listing" match only caught the featured card,
    # since "listing-1" ends in a digit, not the word "listing" — this was
    # the root cause of dealers appearing to have only 1 vehicle.
    # Extracting via JS regex catches both shapes reliably in one pass.
    raw_cards = await page.evaluate(r"""
        () => {
            const cardPattern = /^(recommended-)?listing(-\d+)?$/;
            const cards = Array.from(document.querySelectorAll('[data-testid]'))
                .filter(el => cardPattern.test(el.dataset.testid));
            return cards.map(card => {
                const titleEl = card.querySelector('[data-testid$="-title"]');
                const priceEl = card.querySelector('[data-testid="price-label"]');
                return {
                    title: titleEl ? titleEl.innerText.trim() : null,
                    price_raw: priceEl ? priceEl.innerText.trim() : null,
                    raw_text: card.innerText.trim(),
                };
            });
        }
    """)

    results = []
    for c in raw_cards:
        specs = parse_spec_line(c["raw_text"])
        results.append({
            "title": c["title"],
            "price_raw": c["price_raw"],
            **specs,
            "raw_text": c["raw_text"],
        })

    # Cross-check against the dealer's own stated total (e.g. "53 cars out
    # of 56 offers" or "0 cars"), matching English or German wording. This
    # catches partial-render misses that a raw count alone wouldn't reveal.
    stated_count = None
    try:
        body_text = await page.inner_text("body")
        match = re.search(r"(\d+)\s*(?:cars|Fahrzeuge)\b", body_text, re.IGNORECASE)
        if match:
            stated_count = int(match.group(1))
    except Exception:
        pass

    return results, stated_count


async def scrape_dealer(context, haendler_id: str, slug: str) -> dict | None:
    url = f"https://home.mobile.de/{slug}"
    page = await context.new_page()

    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
    except Exception as e:
        print(f"  ! navigation failed: {e}")
        await page.close()
        return None

    contact = await extract_contact_info(page)
    categories = await discover_categories(page)

    if not categories:
        # Fallback: couldn't open the filter panel for some reason —
        # scrape whatever's on the default page rather than fail entirely.
        categories = [{"value": None, "label": "default"}]

    all_vehicles = []
    category_breakdown = {}
    total_stated = 0
    any_stated = False

    for i, cat in enumerate(categories):
        if cat["value"]:
            cat_url = f"{url}?vc={cat['value']}"
            try:
                await page.goto(cat_url, wait_until="domcontentloaded", timeout=30000)
            except Exception as e:
                print(f"  ! failed to load category '{cat['label']}': {e}")
                continue

        vehicles, stated_count = await extract_vehicle_cards(page)
        for v in vehicles:
            v["category_label"] = cat["label"]
        all_vehicles.extend(vehicles)
        category_breakdown[cat["label"]] = {
            "found": len(vehicles),
            "stated": stated_count,
        }
        if stated_count is not None:
            total_stated += stated_count
            any_stated = True

        if i < len(categories) - 1:
            await asyncio.sleep(random.uniform(1.0, 2.0))

    if not all_vehicles:
        await page.screenshot(path=str(DEBUG_DIR / f"{haendler_id}_no_vehicles.png"))
        title = await page.title()
        print(f"  ! no vehicle cards found across {len(categories)} "
              f"categor{'y' if len(categories)==1 else 'ies'} (page title: '{title}')")
    elif any_stated and len(all_vehicles) != total_stated:
        print(f"  ! possible partial scrape: found {len(all_vehicles)} across "
              f"{len(categories)} categories, dealer states {total_stated} total")

    await page.close()

    return {
        "haendler_id": haendler_id,
        "slug": slug,
        "url": url,
        "contact": contact,
        "category_breakdown": category_breakdown,
        "vehicle_count_found": len(all_vehicles),
        "vehicle_count_stated": total_stated if any_stated else None,
        "vehicles": all_vehicles,
    }


async def accept_cookie_banner(context, first_url: str):
    page = await context.new_page()
    await page.goto(first_url, wait_until="domcontentloaded", timeout=30000)
    for text in ["Alle akzeptieren", "Zustimmen", "Ich stimme zu", "Accept all"]:
        try:
            await page.click(f"text={text}", timeout=4000)
            print(f"[consent] clicked '{text}'")
            break
        except Exception:
            continue
    else:
        print("[consent] no banner found (may already be accepted)")
    await page.close()


async def main():
    with open(DEALERS_CSV, encoding="utf-8-sig") as f:
        dealers = list(csv.DictReader(f))

    # Only dealers with a usable mobile.de slug
    targets = []
    skipped_no_slug = 0
    for d in dealers:
        slug = extract_slug(d["homepage_url"])
        if slug:
            targets.append((d["haendler_id"], slug))
        else:
            skipped_no_slug += 1

    print(f"Total dealers in CSV : {len(dealers)}")
    print(f"Have usable slug     : {len(targets)}")
    print(f"Skipped (no slug)    : {skipped_no_slug}\n")

    if TEST_MODE:
        # Spread the sample across the full list rather than just taking
        # the first N — dealers earlier vs later in the (slug-sorted) list
        # are unrelated in size/template, but a spread catches more variety
        # than a contiguous chunk would.
        step = max(1, len(targets) // TEST_SAMPLE_SIZE)
        targets = targets[::step][:TEST_SAMPLE_SIZE]
        print(f"=== TEST MODE: {len(targets)} dealers (spread sample) ===\n")

    failures = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, channel="chrome")
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/151.0.0.0 Safari/537.36"
            ),
            locale="de-DE",
            viewport={"width": 1440, "height": 900},
        )
        await context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});"
        )

        if targets:
            await accept_cookie_banner(context, f"https://home.mobile.de/{targets[0][1]}")

        for haendler_id, slug in targets:
            out_file = OUTPUT_DIR / f"{haendler_id}.json"
            if out_file.exists():
                try:
                    existing = json.loads(out_file.read_text())
                    if existing.get("vehicle_count_found", 0) > 0:
                        print(f"[skip] {haendler_id} ({slug}) already scraped successfully")
                        continue
                    else:
                        print(f"[retry] {haendler_id} ({slug}) previously found 0 vehicles — retrying")
                except Exception:
                    print(f"[retry] {haendler_id} ({slug}) previous file unreadable — retrying")

            print(f"[fetch] {haendler_id} ({slug})")
            result = await scrape_dealer(context, haendler_id, slug)

            if result is None:
                failures.append((haendler_id, slug, "navigation_failed"))
            elif result["vehicle_count_found"] == 0:
                stated = result["vehicle_count_stated"]
                reason = "confirmed_zero_inventory" if stated == 0 else f"zero_found_but_stated_{stated}"
                failures.append((haendler_id, slug, reason))
                out_file.write_text(json.dumps(result, ensure_ascii=False, indent=2))
            elif (result["vehicle_count_stated"] is not None
                  and result["vehicle_count_found"] != result["vehicle_count_stated"]):
                failures.append((haendler_id, slug,
                                  f"partial_{result['vehicle_count_found']}_of_{result['vehicle_count_stated']}"))
                out_file.write_text(json.dumps(result, ensure_ascii=False, indent=2))
                print(f"  saved {result['vehicle_count_found']} vehicles (partial — dealer states "
                      f"{result['vehicle_count_stated']}), phone: {result['contact']['telephone']}")
            else:
                out_file.write_text(json.dumps(result, ensure_ascii=False, indent=2))
                print(f"  saved {result['vehicle_count_found']} vehicles, "
                      f"phone: {result['contact']['telephone']}")

            await asyncio.sleep(random.uniform(MIN_DELAY, MAX_DELAY))

        await browser.close()

    if failures:
        with open(FAILED_LOG, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["haendler_id", "slug", "reason"])
            writer.writerows(failures)
        print(f"\n{len(failures)} dealers had issues — see {FAILED_LOG}")

    print(f"\nDone. Files saved in: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    asyncio.run(main())