"""
mobile.de dealer scraper — Nordrhein-Westfalen
------------------------------------------------
Instead of reading the visible webpage text, this opens each page in a
real (headless) Chrome browser via Playwright, and listens for the
background network request the page makes to fetch dealer data
(/api/regional/dealer-search/). That request returns clean JSON, which
we save directly — no HTML parsing needed.

Using a real browser matters here because mobile.de is protected by
Akamai bot-detection, which requires a genuine browser session (cookies
alone, via plain requests/httpx, get blocked with "Zugriff verweigert").

SETUP (run once):
    pip install playwright
    playwright install chromium

TEST FIRST:
    Leave TEST_MODE = True and run this script. It will only fetch the
    first 3 pages of the first city, so you can check the output in
    raw_dealer_pages/ before committing to a full run.

    python scrape_dealers.py

Once you've confirmed the JSON files look right, set TEST_MODE = False
and add your real list of cities.
"""

import asyncio
import json
import random
from pathlib import Path
# from playwright.async_api import async_playwright
from patchright.async_api import async_playwright
# If mobile.de keeps returning "Access denied" even in a visible browser,
# try patchright instead — a drop-in Playwright replacement built to
# defeat CDP-based bot detection (which is likely what's happening here):
#   pip install patchright
#   patchright install chrome
# Then comment out the line above and uncomment the line below:
# from patchright.async_api import async_playwright

# ---------------- CONFIG — edit this section ----------------

STATE = "nordrhein-westfalen"

# Your scoped city list. IMPORTANT: mobile.de keeps German umlauts in the
# URL rather than transliterating them (ö/ü/ä, not oe/ue/ae). Confirm each
# slug by visiting it manually in Chrome before trusting it here — check
# the "topCities" / "dealerInArea" links in the JSON preview if unsure.
CITIES = ["köln", "düsseldorf", "dortmund", "essen", "duisburg"]

DEBUG_DIR = Path("debug")
DEBUG_DIR.mkdir(exist_ok=True)

TEST_MODE = False          # True = only 1 city, 3 pages. Set False for real run.
MAX_PAGES_PER_CITY = 200  # safety cap; the script stops earlier once pages run out
MIN_DELAY = 1.5           # seconds between page loads (be polite, avoid triggering bot defenses)
MAX_DELAY = 3.0

OUTPUT_DIR = Path("raw_dealer_pages")
OUTPUT_DIR.mkdir(exist_ok=True)

# --------------------------------------------------------------


async def scrape_city(context, city: str, max_pages: int):
    page_num = 0
    empty_streak = 0

    while page_num < max_pages:
        url = f"https://home.mobile.de/regional/{STATE}/{city}.{page_num}.html"
        out_file = OUTPUT_DIR / f"{city}_{page_num}.json"

        if out_file.exists():
            print(f"[skip] {city} page {page_num} already saved")
            page_num += 1
            continue

        print(f"[fetch] {city} page {page_num}")

        captured = {}

        async def handle_response(response):
            if "/api/regional/dealer-search/" in response.url and response.status == 200:
                try:
                    captured["data"] = await response.json()
                except Exception as e:
                    print(f"  ! could not parse JSON from response: {e}")

        page = await context.new_page()
        page.on("response", handle_response)

        try:
            await page.goto(url, wait_until="networkidle", timeout=30000)
        except Exception as e:
            print(f"  ! navigation failed: {e}")
            await page.close()
            break

        await page.close()

        if "data" not in captured:
            print(f"  ! no dealer data captured on {city} page {page_num} — stopping this city")
            # Debug aids: reopen the page briefly to grab a screenshot and title,
            # so you can see what actually loaded (404? redirect? blocked?).
            debug_page = await context.new_page()
            try:
                await debug_page.goto(url, timeout=30000)
                title = await debug_page.title()
                print(f"  debug: page title was '{title}', current URL: {debug_page.url}")
                await debug_page.screenshot(path=str(DEBUG_DIR / f"{city}_{page_num}_fail.png"))
                print(f"  debug: screenshot saved to {DEBUG_DIR / f'{city}_{page_num}_fail.png'}")
            except Exception as e:
                print(f"  debug: could not even load page for inspection: {e}")
            await debug_page.close()
            break

        dealer_list = captured["data"].get("dealerList", [])
        result_count = captured["data"].get("resultCount")
        pagination = captured["data"].get("paginationConfig", {})
        max_page_count = pagination.get("maxPageCount")

        if not dealer_list:
            empty_streak += 1
            print(f"  ! empty dealer list on page {page_num}")
            if empty_streak >= 2:
                print(f"[done] {city}: two empty pages in a row, stopping")
                break
        else:
            empty_streak = 0
            out_file.write_text(
                json.dumps(captured["data"], ensure_ascii=False, indent=2)
            )
            print(f"  saved {len(dealer_list)} dealers "
                  f"(resultCount={result_count}, maxPageCount={max_page_count})")

        if max_page_count is not None and page_num >= max_page_count:
            print(f"[done] {city}: reached last page ({max_page_count})")
            break

        page_num += 1
        await asyncio.sleep(random.uniform(MIN_DELAY, MAX_DELAY))


async def accept_cookie_banner(context, first_url: str):
    """Visit one page first just to click through the consent banner."""
    page = await context.new_page()
    await page.goto(first_url, timeout=30000)

    for text in ["Alle akzeptieren", "Zustimmen", "Ich stimme zu", "Accept all"]:
        try:
            await page.click(f"text={text}", timeout=4000)
            print(f"[consent] clicked '{text}'")
            break
        except Exception:
            continue
    else:
        print("[consent] no banner found (may already be accepted, or page didn't load it)")

    await page.close()


async def main():
    cities_to_run = CITIES[:1] if TEST_MODE else CITIES
    pages_limit = 3 if TEST_MODE else MAX_PAGES_PER_CITY

    if TEST_MODE:
        print("=== TEST MODE: 1 city, 3 pages max ===\n")

    async with async_playwright() as p:
        # headless=False: run a real visible Chrome window. Akamai's bot
        # detection specifically flags headless browsers, so a visible
        # window is far more likely to pass. channel="chrome" uses your
        # actual installed Chrome (not Playwright's bundled Chromium),
        # which has a more "normal" fingerprint.
        browser = await p.chromium.launch(headless=False, channel="chrome")
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/151.0.0.0 Safari/537.36"
            ),
            locale="de-DE",
            viewport={"width": 1440, "height": 900},
        )
        # Hide the automation flag that bot-detection services check for.
        await context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});"
        )

        first_url = f"https://home.mobile.de/regional/{STATE}/{cities_to_run[0]}.0.html"
        await accept_cookie_banner(context, first_url)

        for city in cities_to_run:
            print(f"\n--- {city} ---")
            await scrape_city(context, city, pages_limit)

        await browser.close()

    print(f"\nDone. Files saved in: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    asyncio.run(main())