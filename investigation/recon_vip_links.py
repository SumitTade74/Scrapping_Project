"""
RECON ONLY - does not touch scrape_dealer_contacts.py or any existing data.
Goal: find out where each vehicle card's own detail-page link actually lives
in the DOM, using real evidence instead of guessing (Known Issue #25).
"""
import asyncio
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
        await asyncio.sleep(1.5)

        for text in ["Einverstanden", "Alle akzeptieren", "Zustimmen", "Ich stimme zu", "Accept all"]:
            try:
                await page.click(f"text={text}", timeout=2500)
                print(f"Dismissed consent banner: '{text}'")
                break
            except Exception:
                continue

        try:
            await page.wait_for_selector('[data-testid="price-label"]', timeout=12000)
        except Exception:
            print("price-label selector never appeared - page may not have loaded listings.")

        cards = await page.evaluate(r"""
            () => {
                const cardPattern = /^(recommended-)?listing(-\d+)?$/;
                const cards = Array.from(document.querySelectorAll('[data-testid]'))
                    .filter(el => cardPattern.test(el.dataset.testid));
                return cards.slice(0, 3).map(card => {
                    const titleEl = card.querySelector('[data-testid$="-title"]');
                    const isAnchor = card.tagName === 'A';
                    const selfHref = isAnchor ? card.href : null;
                    const descendantAnchors = Array.from(card.querySelectorAll('a')).map(a => a.href);
                    let ancestorHref = null;
                    let el = card.parentElement;
                    for (let i = 0; i < 4 && el; i++) {
                        if (el.tagName === 'A') { ancestorHref = el.href; break; }
                        el = el.parentElement;
                    }
                    return {
                        title: titleEl ? titleEl.innerText.trim() : null,
                        testid: card.dataset.testid,
                        tagName: card.tagName,
                        self_href: selfHref,
                        descendant_hrefs: descendantAnchors,
                        ancestor_href: ancestorHref,
                    };
                });
            }
        """)

        print(f"\nFound {len(cards)} cards inspected (showing up to 3):\n")
        for c in cards:
            print(c)
            print()

        await asyncio.sleep(3)  # keep window open briefly so you can look too
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())