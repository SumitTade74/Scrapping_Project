
import asyncio
import csv
import json
from pathlib import Path
from patchright.async_api import async_playwright

from scrape_dealer_contacts import scrape_dealer, accept_cookie_banner, OUTPUT_DIR

FAILURES_CSV = Path("dealer_contacts_failures.csv")
STILL_FAILED_CSV = Path("dealer_contacts_failures_retry.csv")
PRIME_URL = "https://home.mobile.de/regional/nordrhein-westfalen/0.html"


async def main():
    with open(FAILURES_CSV, encoding="utf-8-sig") as f:
        failed = list(csv.DictReader(f))

    print(f"Erneuter Versuch (retrying) {len(failed)} zuvor fehlgeschlagene Händler (previously failed dealers), alle als TIEF (all as DEEP)...\n")

    still_failed = []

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

        if failed:
            await accept_cookie_banner(context, PRIME_URL)

        for row in failed:
            haendler_id = row["haendler_id"]
            slug = row["slug"]
            out_file = OUTPUT_DIR / f"{haendler_id}.json"

            if out_file.exists():
                print(f"[übersprungen (skip)] {haendler_id} hat bereits eine Datei (already has a file)")
                continue

            print(f"[erneut (retry)] {haendler_id} ({slug})")
            result = await scrape_dealer(context, haendler_id, slug, deep=True)

            if result is None:
                print(f"  ! immer noch fehlgeschlagen (still failing)")
                still_failed.append((haendler_id, slug, "navigation_failed_retry"))
            else:
                try:
                    out_file.write_text(json.dumps(result, ensure_ascii=False, indent=2))
                    print(f"  gespeichert (saved): {result.get('vehicle_count_found', 0)} Fahrzeuge (vehicles)")
                except OSError as e:
                    print(f"  ! Schreiben fehlgeschlagen (write failed): {e}")
                    still_failed.append((haendler_id, slug, f"write_failed: {e}"))

            await asyncio.sleep(2.0)

        await browser.close()

    if still_failed:
        with open(STILL_FAILED_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["haendler_id", "slug", "reason"])
            writer.writerows(still_failed)
        print(f"\n{len(still_failed)} Händler (dealers) immer noch fehlgeschlagen (still failing) - siehe (see) {STILL_FAILED_CSV}")
    else:
        print("\nAlle zuvor fehlgeschlagenen Händler erfolgreich wiederhergestellt (all previously failed dealers successfully recovered).")


if __name__ == "__main__":
    asyncio.run(main())