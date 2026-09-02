import asyncio, re
from patchright.async_api import async_playwright

# Known ground truth: this dealer has 7 real vehicles (from a prior deep scrape)
URL = "https://home.mobile.de/AutohausHochlamark"

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, channel="chrome")
        page = await browser.new_page()
        await page.goto(URL, wait_until="domcontentloaded", timeout=30000)
        await asyncio.sleep(2.0)

        body_text = await page.inner_text("body")

        print("=== Context around every digit sequence near 1-3 digits ===\n")
        for m in re.finditer(r"\b\d{1,3}\b", body_text):
            start = max(0, m.start() - 25)
            end = min(len(body_text), m.end() + 25)
            snippet = body_text[start:end].replace("\n", " | ")
            print(f"...{snippet}...")

        await browser.close()

asyncio.run(main())