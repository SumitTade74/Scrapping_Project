import asyncio
import re
from patchright.async_api import async_playwright

TEST_URL = "https://home.mobile.de/3HAUTOMOBILEGMBH"
TARGET_TITLE = "Opel Mokka 1.2 Turbo Elegance"


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, channel="chrome")
        context = await browser.new_context(
            user_agent=("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/151.0.0.0 Safari/537.36"),
            locale="de-DE",
            viewport={"width": 1440, "height": 900},
        )
        page = await context.new_page()
        await page.goto(TEST_URL, wait_until="domcontentloaded", timeout=30000)
        await asyncio.sleep(2.5)
        for text in ["Einverstanden", "Alle akzeptieren", "Zustimmen", "Ich stimme zu", "Accept all"]:
            try:
                await page.click(f"text={text}", timeout=2000)
                break
            except Exception:
                continue
        await page.wait_for_selector('[data-testid="price-label"]', timeout=12000)
        await asyncio.sleep(1.5)

        # Search by TEXT instead of counting positions - sidesteps whatever
        # hidden/duplicate element broke index-based counting earlier.
        matches = page.locator('[data-testid="recommended-listing"], [data-testid^="listing-"]').filter(has_text=TARGET_TITLE)
        match_count = await matches.count()
        print(f"Found {match_count} card(s) matching '{TARGET_TITLE}'")

        if match_count == 0:
            print("No match - title text may differ slightly on page reload.")
        else:
            card = matches.first
            await card.click(timeout=8000, force=True)
            await asyncio.sleep(2.5)
            url = page.url
            m = re.search(r"[?&]id=(\d+)", url)
            print(f"\nReal VIP url: {url}")
            print(f"Real VIP id: {m.group(1) if m else 'NOT FOUND'}")
            print(f"Garbled adId was: 38478292474976")

        await asyncio.sleep(4)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())

