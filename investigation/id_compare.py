import asyncio
import re
from patchright.async_api import async_playwright

TEST_URL = "https://home.mobile.de/AH-THORWESTEN"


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
                await page.click(f"text={text}", timeout=2500)
                print(f"Dismissed consent banner: '{text}'")
                break
            except Exception:
                continue

        await page.wait_for_selector('[data-testid="price-label"]', timeout=12000)
        await asyncio.sleep(1.5)

        # Step 1: read adId for the first 3 cards directly from the DOM, no clicking
        cards_info = await page.evaluate(r"""
            () => {
                const cardPattern = /^(recommended-)?listing(-\d+)?$/;
                const cards = Array.from(document.querySelectorAll('[data-testid]'))
                    .filter(el => cardPattern.test(el.dataset.testid));
                return cards.slice(0, 3).map(card => {
                    const titleEl = card.querySelector('[data-testid$="-title"]');
                    const financeLink = card.querySelector('a[href*="adId="]');
                    return {
                        title: titleEl ? titleEl.innerText.trim() : null,
                        finance_href: financeLink ? financeLink.href : null,
                    };
                });
            }
        """)

        results = []
        for c in cards_info:
            ad_id = None
            if c["finance_href"]:
                m = re.search(r"adId=(\d+)", c["finance_href"])
                ad_id = m.group(1) if m else None
            results.append({"title": c["title"], "adId_from_dom": ad_id})

        print("\n--- adId read directly from page (no click) ---")
        for r in results:
            print(r)

        # Step 2: click each of those same 3 cards in turn, capture the real VIP id, go back
        print("\n--- Now clicking each card to compare against real VIP id ---")
        for i in range(3):
            card = page.locator('[data-testid="recommended-listing"], [data-testid^="listing-"]').nth(i)
            title = await card.locator('[data-testid$="-title"]').inner_text()
            await card.click(timeout=8000, force=True)
            await asyncio.sleep(2)
            url = page.url
            m = re.search(r"[?&]id=(\d+)", url)
            real_id = m.group(1) if m else None
            print(f"Card {i}: '{title}' -> real VIP id = {real_id}")
            await page.go_back(wait_until="domcontentloaded", timeout=15000)
            await page.wait_for_selector('[data-testid="price-label"]', timeout=12000)
            await asyncio.sleep(1.5)

        await asyncio.sleep(3)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
