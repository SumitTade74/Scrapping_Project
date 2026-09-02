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

        new_page_holder = {}

        async def on_new_page(new_page):
            new_page_holder["page"] = new_page

        context.on("page", on_new_page)

        card = page.locator('[data-testid="recommended-listing"]').first
        title_before = await card.locator('[data-testid$="-title"]').inner_text()
        print(f"\nClicking card (force=True): {title_before}")

        await card.click(timeout=8000, force=True)
        await asyncio.sleep(2.5)

        if "page" in new_page_holder:
            result_page = new_page_holder["page"]
            await result_page.wait_for_load_state("domcontentloaded", timeout=10000)
            print(f"\n>>> Opened in NEW TAB: {result_page.url}")
        else:
            print(f"\n>>> Current page URL after click: {page.url}")

        await asyncio.sleep(4)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
