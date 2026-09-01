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
        await asyncio.sleep(1.5)
        for text in ["Einverstanden", "Alle akzeptieren", "Zustimmen", "Ich stimme zu", "Accept all"]:
            try:
                await page.click(f"text={text}", timeout=2000)
                break
            except Exception:
                continue
        await asyncio.sleep(1.5)

        html = await page.content()
        matches = list(re.finditer(r".{40}customerId.{60}", html))
        print(f"Found {len(matches)} occurrences of 'customerId' in page HTML.\n")
        for m in matches[:8]:
            print(m.group(0))
            print("---")

        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
