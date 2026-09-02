import asyncio
import re
from patchright.async_api import async_playwright

VEHICLE_ID = "457978852"   # real Lexus from 3HAUTOMOBILEGMBH, confirmed valid
DEALER_URL = "https://home.mobile.de/3HAUTOMOBILEGMBH"

# Option D: alternative public VIP URL formats that may not need customerId
CANDIDATES = [
    ("details.html", f"https://www.mobile.de/fahrzeuge/details.html?id={VEHICLE_ID}"),
    ("suchen/details", f"https://suchen.mobile.de/fahrzeuge/details.html?id={VEHICLE_ID}"),
    ("home vip id+vc only", f"https://home.mobile.de/home/vip?id={VEHICLE_ID}&vc=Car"),
]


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

        print("=== OPTION D: alternative VIP URL formats (no customerId) ===\n")
        for label, url in CANDIDATES:
            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                await asyncio.sleep(2)
                for t in ["Einverstanden", "Alle akzeptieren", "Zustimmen", "Accept all"]:
                    try:
                        await page.click(f"text={t}", timeout=1200)
                        break
                    except Exception:
                        continue
                await asyncio.sleep(1.5)
                body = (await page.inner_text("body"))[:200].replace("\n", " | ")
                has_tech = await page.locator('[data-testid="vip-technical-data-box"]').count()
                print(f"[{label}]")
                print(f"   final url : {page.url[:110]}")
                print(f"   tech box  : {'FOUND' if has_tech else 'not found'}")
                print(f"   body      : {body}\n")
            except Exception as e:
                print(f"[{label}] ERROR: {e}\n")

        print("\n=== OPTION A: does the dealer page URL expose customerId after load? ===\n")
        await page.goto(DEALER_URL, wait_until="domcontentloaded", timeout=30000)
        await asyncio.sleep(3)
        print(f"   dealer url after load: {page.url}")

        print("\n=== OPTION B: is customerId inside the ld+json block? ===\n")
        try:
            scripts = await page.eval_on_selector_all(
                'script[type="application/ld+json"]',
                "els => els.map(el => el.textContent)",
            )
            print(f"   found {len(scripts)} ld+json blocks")
            for i, s in enumerate(scripts):
                if "customerId" in s or "customer" in s.lower():
                    print(f"   block {i} MENTIONS customer:")
                    print("   " + s[:400])
                else:
                    print(f"   block {i}: no customer mention ({len(s)} chars)")
        except Exception as e:
            print(f"   ERROR: {e}")

        await asyncio.sleep(3)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
