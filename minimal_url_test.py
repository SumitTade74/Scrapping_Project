import asyncio
from patchright.async_api import async_playwright

TEST_URL = "https://home.mobile.de/home/vip?id=450487658"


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

        await asyncio.sleep(2)
        title = await page.title()
        body_snippet = (await page.inner_text("body"))[:500]
        print(f"\nPage title: {title}")
        print(f"\nFirst 500 chars of body text:\n{body_snippet}")

        await asyncio.sleep(4)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())

