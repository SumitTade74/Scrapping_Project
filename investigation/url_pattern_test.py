import asyncio
from patchright.async_api import async_playwright

VEHICLE_ID = "450487658"   # the Vito, confirmed real vehicle on AH-THORWESTEN
CUSTOMER_ID = "455869"     # this dealer's customerId, confirmed from earlier click
VC = "Car"

CANDIDATES = [
    ("id + customerId", f"https://home.mobile.de/home/vip?id={VEHICLE_ID}&customerId={CUSTOMER_ID}"),
    ("id + vc", f"https://home.mobile.de/home/vip?id={VEHICLE_ID}&vc={VC}"),
    ("id + customerId + vc", f"https://home.mobile.de/home/vip?id={VEHICLE_ID}&customerId={CUSTOMER_ID}&vc={VC}"),
    ("id + customerId + vc + ref=srp", f"https://home.mobile.de/home/vip?id={VEHICLE_ID}&customerId={CUSTOMER_ID}&vc={VC}&ref=srp"),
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

        for label, url in CANDIDATES:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await asyncio.sleep(1.5)
            for text in ["Einverstanden", "Alle akzeptieren", "Zustimmen", "Ich stimme zu", "Accept all"]:
                try:
                    await page.click(f"text={text}", timeout=1500)
                    break
                except Exception:
                    continue
            await asyncio.sleep(1)
            body_snippet = (await page.inner_text("body"))[:150].replace("\n", " | ")
            status = "BAD REQUEST" if "Bad Request" in body_snippet else "OK-looking"
            print(f"[{status}] {label}\n    -> {body_snippet}\n")

        await asyncio.sleep(3)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())

