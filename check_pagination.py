import asyncio
from patchright.async_api import async_playwright

# Known ground truth: this dealer has 215 real Motorrad listings,
# confirmed capped at 20 in our last scrape.
URL = "https://home.mobile.de/KOHL-MOTORRAD"

async def count_cards(page):
    return await page.locator('[data-testid$="listing"], [data-testid*="listing-"]').count()

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, channel="chrome")
        page = await browser.new_page()
        await page.goto(URL, wait_until="domcontentloaded", timeout=30000)
        await asyncio.sleep(2.0)

        # Dismiss consent banner if present
        for text in ["Einverstanden", "Alle akzeptieren", "Zustimmen"]:
            try:
                await page.click(f"text={text}", timeout=1500)
                break
            except Exception:
                continue

        # Click the Motorrad checkbox
        try:
            await page.click("text=Motorrad", timeout=5000)
            await asyncio.sleep(1.5)
        except Exception as e:
            print("Could not click Motorrad filter:", e)

        before = await count_cards(page)
        print(f"Vehicle cards visible BEFORE scrolling: {before}")

        # Scroll to the very bottom, several times, waiting between each
        for i in range(5):
            await page.keyboard.press("End")
            await asyncio.sleep(1.5)
            current = await count_cards(page)
            print(f"After scroll #{i+1}: {current} cards visible")

        after = await count_cards(page)
        print(f"\nVehicle cards visible AFTER scrolling: {after}")

        # Look for any button/link text suggesting pagination
        body_text = await page.inner_text("body")
        for keyword in ["mehr laden", "weitere", "nächste", "Seite 2", "load more", "Mehr anzeigen"]:
            if keyword.lower() in body_text.lower():
                idx = body_text.lower().find(keyword.lower())
                print(f"\nFound possible pagination text: '{keyword}'")
                print(f"Context: ...{body_text[max(0,idx-50):idx+80]}...")

        await page.screenshot(path="pagination_check.png", full_page=True)
        print("\nFull-page screenshot saved: pagination_check.png")

        print("\nBrowser stays open - scroll down manually and look for yourself too.")
        input("Press ENTER to close...")
        await browser.close()

asyncio.run(main())