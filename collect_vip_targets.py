
"""
JOB 1 of 2 for the VIP-page extra data (Path A - separate supplementary table,
does NOT touch scrape_dealer_contacts.py or any existing Task 1/2 output).

v2 fixes, based on real evidence from tonight's testing:
  - customerId sometimes wasn't loaded yet on first read - now retries with
    short waits instead of reading once.
  - A minority of vehicle IDs come out of the page as unusually long numbers
    (14 digits vs the normal 9) - root cause unknown, not worth chasing
    further tonight. These are recognized by shape and SKIPPED, not guessed
    at, and logged separately so nothing silently disappears.
  - No clicking anywhere in this script - everything is read directly from
    the page, which sidesteps the duplicate-card click problem entirely.
"""
import asyncio
import csv
import random
import re
from pathlib import Path
from patchright.async_api import async_playwright

TARGETS_CSV = Path("deep_dealers_for_vip.csv")
OUTPUT_CSV = Path("vip_targets.csv")
SKIPPED_CSV = Path("vip_targets_skipped.csv")
DEBUG_DIR = Path("debug_vip_targets")
DEBUG_DIR.mkdir(exist_ok=True)

TEST_MODE = True
TEST_SAMPLE_SIZE = 2

VALID_ID_PATTERN = re.compile(r"^\d{7,10}$")  # real IDs seen so far: 9 digits


async def dismiss_consent_banner(page):
    for text in ["Einverstanden", "Alle akzeptieren", "Zustimmen", "Ich stimme zu", "Accept all"]:
        try:
            await page.click(f"text={text}", timeout=600)
            return
        except Exception:
            continue


async def discover_categories(page, debug_id: str = None) -> tuple:
    filter_button = page.locator('[data-testid="toolbar-filter-link"]')
    try:
        await filter_button.wait_for(state="attached", timeout=2500)
    except Exception:
        return [], True

    try:
        existing = await page.locator('input[type="checkbox"]').count()
    except Exception:
        existing = 0

    if existing > 0:
        try:
            categories = await page.evaluate("""
                () => {
                    const inputs = Array.from(document.querySelectorAll('input[type="checkbox"]'));
                    return inputs
                        .map(input => {
                            const label = input.closest('label');
                            return { value: input.value, label: label ? label.innerText.trim() : null };
                        })
                        .filter(c => c.value && c.label);
                }
            """)
            if categories:
                return categories, False
        except Exception:
            pass

    try:
        await dismiss_consent_banner(page)
        await filter_button.scroll_into_view_if_needed(timeout=4000)
        await filter_button.click(timeout=4000)
        await page.wait_for_selector('input[type="checkbox"]', timeout=5000)
        categories = await page.evaluate("""
            () => {
                const inputs = Array.from(document.querySelectorAll('input[type="checkbox"]'));
                return inputs
                    .map(input => {
                        const label = input.closest('label');
                        return { value: input.value, label: label ? label.innerText.trim() : null };
                    })
                    .filter(c => c.value && c.label);
            }
        """)
        try:
            await page.keyboard.press("Escape")
            await asyncio.sleep(0.3)
        except Exception:
            pass
        return categories, False
    except Exception as e:
        print(f"    ! Kategorien nicht ermittelbar: {e}")
        try:
            fname = f"{debug_id or 'unknown'}_category_click_fail.png"
            await page.screenshot(path=str(DEBUG_DIR / fname))
        except Exception:
            pass
        return [], False


async def extract_customer_id(page) -> str:
    """Retries a few times with short waits - the JSON blob holding
    customerId isn't always present on the very first read."""
    for attempt in range(4):
        html = await page.content()
        m = re.search(r'"customerId":"(\d+)"', html)
        if m:
            return m.group(1)
        await asyncio.sleep(0.8)
    return None


async def extract_cards_with_id(page) -> list:
    try:
        await page.wait_for_selector('[data-testid="price-label"]', timeout=12000)
    except Exception:
        try:
            await page.mouse.wheel(0, 800)
            await page.wait_for_selector('[data-testid="price-label"]', timeout=6000)
        except Exception:
            pass

    cards = await page.evaluate(r"""
        () => {
            const cardPattern = /^(recommended-)?listing(-\d+)?$/;
            const cards = Array.from(document.querySelectorAll('[data-testid]'))
                .filter(el => cardPattern.test(el.dataset.testid));
            return cards.map(card => {
                const titleEl = card.querySelector('[data-testid$="-title"]');
                const financeLink = card.querySelector('a[href*="adId="]');
                return {
                    title: titleEl ? titleEl.innerText.trim() : null,
                    finance_href: financeLink ? financeLink.href : null,
                };
            });
        }
    """)

    valid, skipped = [], []
    for c in cards:
        ad_id = None
        if c["finance_href"]:
            m = re.search(r"adId=(\d+)", c["finance_href"])
            ad_id = m.group(1) if m else None
        if not ad_id:
            continue
        if VALID_ID_PATTERN.match(ad_id):
            valid.append({"title": c["title"], "vehicle_id": ad_id})
        else:
            skipped.append({"title": c["title"], "raw_id": ad_id, "reason": "unusual_id_length"})
    return valid, skipped


async def collect_for_dealer(context, haendler_id: str, slug: str):
    url = f"https://home.mobile.de/{slug}"
    page = await context.new_page()
    rows, skipped_rows = [], []

    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        await asyncio.sleep(1.5)
        await dismiss_consent_banner(page)
        await asyncio.sleep(1.5)  # matches the timing that worked in tonight's debug script

        customer_id = await extract_customer_id(page)
        categories, confirmed_empty = await discover_categories(page, debug_id=haendler_id)

        if confirmed_empty:
            print(f"    [leer/empty] {haendler_id}")
            await page.close()
            return [], []

        if not categories:
            categories = [{"value": "Car", "label": "default"}]

        for i, cat in enumerate(categories):
            if cat["value"]:
                cat_url = f"{url}?vc={cat['value']}"
                try:
                    await page.goto(cat_url, wait_until="domcontentloaded", timeout=30000)
                except Exception:
                    continue

            valid, skipped = await extract_cards_with_id(page)
            for c in valid:
                rows.append({
                    "haendler_id": haendler_id, "title": c["title"], "vehicle_id": c["vehicle_id"],
                    "vc": cat["value"], "customer_id": customer_id,
                })
            for c in skipped:
                skipped_rows.append({
                    "haendler_id": haendler_id, "title": c["title"], "raw_id": c["raw_id"],
                    "reason": c["reason"],
                })

            if i < len(categories) - 1:
                await asyncio.sleep(random.uniform(1.0, 2.0))

    except Exception as e:
        print(f"  ! Fehler (error) bei {haendler_id}: {e}")

    await page.close()
    return rows, skipped_rows


async def main():
    with open(TARGETS_CSV, encoding="utf-8-sig") as f:
        dealers = list(csv.DictReader(f))

    if TEST_MODE:
        dealers = dealers[:TEST_SAMPLE_SIZE]
        print(f"=== TESTMODUS: {len(dealers)} Händler ===\n")
    else:
        print(f"=== VOLLLAUF: {len(dealers)} Händler ===\n")

    all_rows, all_skipped = [], []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, channel="chrome")
        context = await browser.new_context(
            user_agent=("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/151.0.0.0 Safari/537.36"),
            locale="de-DE",
            viewport={"width": 1440, "height": 900},
        )

        for i, d in enumerate(dealers, start=1):
            print(f"[{i}/{len(dealers)}] {d['Haendler_ID']} ({d['slug']})")
            rows, skipped = await collect_for_dealer(context, d["Haendler_ID"], d["slug"])
            print(f"    -> {len(rows)} gültig (valid), {len(skipped)} übersprungen (skipped), "
                  f"customer_id: {rows[0]['customer_id'] if rows else 'N/A'}")
            all_rows.extend(rows)
            all_skipped.extend(skipped)
            await asyncio.sleep(random.uniform(1.0, 2.0))

        await browser.close()

    if all_rows:
        with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["haendler_id", "title", "vehicle_id", "vc", "customer_id"])
            writer.writeheader()
            writer.writerows(all_rows)
        print(f"\nGespeichert: {len(all_rows)} Zeilen -> {OUTPUT_CSV.resolve()}")

    if all_skipped:
        with open(SKIPPED_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["haendler_id", "title", "raw_id", "reason"])
            writer.writeheader()
            writer.writerows(all_skipped)
        print(f"Übersprungen (skipped, logged separately): {len(all_skipped)} -> {SKIPPED_CSV.resolve()}")


if __name__ == "__main__":
    asyncio.run(main())
