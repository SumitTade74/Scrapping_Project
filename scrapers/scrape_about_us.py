"""
mobile.de "About Us" scraper — secondary contact fields
-----------------------------------------------------------
Covers the fields not available elsewhere:
  2. Telephone Number, MobilTelefon, Fax Number, Email ID

IMPORTANT — set expectations correctly:
This modal's content is NOT consistently structured across dealers.
Some show clean labeled fields (address / contact / "We speak" / imprint
with owner name). Others show only free-text marketing copy the dealer
wrote themselves, with a phone number sitting inline in a sentence,
if at all. Because of this, there's no single reliable "phone field" to
target — instead this grabs the whole modal's visible text and pattern-
matches for anything that looks like a phone number or email.

Expect MANY blanks. That's a correct, honest result — these are optional
fields most dealers never filled in, not a scraping failure. The task
spec explicitly allows leaving fields blank when not present.

SETUP: same as the other scrapers (patchright + visible Chrome).

TEST FIRST:
    Leave TEST_MODE = True, run this, check a few output files, then
    set TEST_MODE = False for the full run.

    python scrape_about_us.py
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
OUTPUT_DIR = Path("raw_about_us")
DEBUG_DIR = Path("debug/about_us")

TEST_MODE = True
TEST_SAMPLE_SIZE = 15
MIN_DELAY = 2.0
MAX_DELAY = 4.0

OUTPUT_DIR.mkdir(exist_ok=True)
DEBUG_DIR.mkdir(exist_ok=True)

# Matches German phone numbers in common written forms:
# +49 177-5969258 / +49 (0)231 9976350117 / 0231 9976350 / +49177 5969258
PHONE_PATTERN = re.compile(
    r"(?:\+49|0049|0)\s*\(?0?\)?[\s\-]?\d{2,5}[\s\-]?\d{3,12}"
)
EMAIL_PATTERN = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
# German mobile numbers start 015x/016x/017x (with or without +49 prefix)
MOBILE_PREFIX_PATTERN = re.compile(r"(?:\+49|0049|0)\s*1[5-7]\d")


def extract_slug(homepage_url: str) -> str:
    if not homepage_url or "home.mobile.de" not in homepage_url:
        return ""
    return urlparse(homepage_url).path.strip("/")


def classify_phone_numbers(modal_text: str, known_primary: str = None) -> dict:
    all_numbers = [m.strip() for m in PHONE_PATTERN.findall(modal_text)]

    def norm(n):
        return re.sub(r"[\s\-()]", "", n)

    seen = set()
    unique_numbers = []
    for n in all_numbers:
        key = norm(n)
        if key not in seen and len(key) >= 7:
            seen.add(key)
            unique_numbers.append(n)

    if known_primary:
        primary_key = norm(known_primary)
        unique_numbers = [n for n in unique_numbers if norm(n) != primary_key]

    mobile = None
    secondary = None
    for n in unique_numbers:
        if MOBILE_PREFIX_PATTERN.search(n) and mobile is None:
            mobile = n
        elif secondary is None:
            secondary = n

    fax = None
    for match in re.finditer(r"Fax[:\s]*([+\d][\d\s\-()]{6,})", modal_text, re.IGNORECASE):
        fax = match.group(1).strip()
        break

    return {
        "secondary_phone": secondary,
        "mobile_phone": mobile,
        "fax": fax,
        "all_numbers_found": unique_numbers,
    }


async def scrape_about_us(context, haendler_id: str, slug: str):
    url = f"https://home.mobile.de/{slug}"
    page = await context.new_page()

    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        await asyncio.sleep(1.5)
    except Exception as e:
        print(f"  ! navigation failed: {e}")
        await page.close()
        return None

    modal_text = None
    try:
        clicked = False
        for text in ["About Us", "Über uns", "Impressum"]:
            try:
                await page.click(f"text={text}", timeout=4000)
                clicked = True
                break
            except Exception:
                continue

        if not clicked:
            print(f"  ! could not find About Us button")
            await page.screenshot(path=str(DEBUG_DIR / f"{haendler_id}_no_button.png"))
            await page.close()
            return {"haendler_id": haendler_id, "slug": slug, "modal_found": False}

        await page.wait_for_selector('[data-testid="modal:wrapper"]', timeout=8000)
        await asyncio.sleep(0.5)

        # No visible "Show"/"Anzeigen" label exists in this modal — the
        # masked number itself ("+49 (0)... ...") is likely the click
        # target. Try clicking directly on it.
        for reveal_text in ["Show", "Anzeigen", "anzeigen", "+49"]:
            try:
                await page.click(
                    f'[data-testid="modal:wrapper"] :text("{reveal_text}")',
                    timeout=2500,
                )
                await asyncio.sleep(0.8)
                break
            except Exception:
                continue

        modal_el = await page.query_selector('[data-testid="modal:wrapper"]')
        modal_text = await modal_el.inner_text() if modal_el else None

    except Exception as e:
        print(f"  ! modal extraction failed: {e}")
        await page.screenshot(path=str(DEBUG_DIR / f"{haendler_id}_modal_fail.png"))

    await page.close()

    if not modal_text:
        return {"haendler_id": haendler_id, "slug": slug, "modal_found": False}

    email_match = EMAIL_PATTERN.search(modal_text)
    phones = classify_phone_numbers(modal_text)

    return {
        "haendler_id": haendler_id,
        "slug": slug,
        "modal_found": True,
        "email": email_match.group(0) if email_match else None,
        **phones,
        "raw_modal_text": modal_text.strip(),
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

    targets = []
    for d in dealers:
        slug = extract_slug(d.get("homepage_url", ""))
        if slug:
            targets.append((d["haendler_id"], slug))

    print(f"Total dealers with usable slug: {len(targets)}")

    if TEST_MODE:
        step = max(1, len(targets) // TEST_SAMPLE_SIZE)
        targets = targets[::step][:TEST_SAMPLE_SIZE]
        print(f"=== TEST MODE: {len(targets)} dealers (spread sample) ===\n")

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

        found_count = 0
        for haendler_id, slug in targets:
            out_file = OUTPUT_DIR / f"{haendler_id}.json"
            if out_file.exists():
                print(f"[skip] {haendler_id} already scraped")
                continue

            print(f"[fetch] {haendler_id} ({slug})")
            result = await scrape_about_us(context, haendler_id, slug)

            if result:
                out_file.write_text(json.dumps(result, ensure_ascii=False, indent=2))
                if result.get("modal_found"):
                    found_count += 1
                    print(f"  email: {result.get('email')}, "
                          f"secondary: {result.get('secondary_phone')}, "
                          f"mobile: {result.get('mobile_phone')}, "
                          f"fax: {result.get('fax')}")

            await asyncio.sleep(random.uniform(MIN_DELAY, MAX_DELAY))

        await browser.close()

    print(f"\nModal found for {found_count}/{len(targets)} dealers")
    print(f"Done. Files saved in: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    asyncio.run(main())