
import asyncio
import re
from patchright.async_api import async_playwright

TEST_URL = "https://home.mobile.de/3HAUTOMOBILEGMBH"  # C0000237 - same dealer as the failed run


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
        await asyncio.sleep(1.5)

        # --- Bug 1: is customerId in the HTML at all, right now? ---
        html = await page.content()
        matches = list(re.finditer(r".{30}customerId.{50}", html))
        print(f"=== BUG 1: found {len(matches)} occurrences of 'customerId' ===")
        for m in matches[:5]:
            print(m.group(0))
            print("---")

        # --- Bug 2: raw finance href for cards, especially the two known-bad ones ---
        await page.wait_for_selector('[data-testid="price-label"]', timeout=12000)
        cards = await page.evaluate(r"""
            () => {
                const cardPattern = /^(recommended-)?listing(-\d+)?$/;
                const cards = Array.from(document.querySelectorAll('[data-testid]'))
                    .filter(el => cardPattern.test(el.dataset.testid));
                return cards.map(card => {
                    const titleEl = card.querySelector('[data-testid$="-title"]');
                    const allFinanceLinks = Array.from(card.querySelectorAll('a[href*="adId="]')).map(a => a.href);
                    return {
                        title: titleEl ? titleEl.innerText.trim() : null,
                        all_finance_hrefs: allFinanceLinks,
                    };
                });
            }
        """)
        print(f"\n=== BUG 2: {len(cards)} cards found ===")
        for c in cards:
            print(c["title"])
            for href in c["all_finance_hrefs"]:
                print("   ", href)
            print()

        await asyncio.sleep(3)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
