import asyncio
import re
from patchright.async_api import async_playwright

DEALER_URL = "https://home.mobile.de/3HAUTOMOBILEGMBH"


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

        hits = []

        def on_request(req):
            if "customerId" in req.url:
                m = re.search(r"customerId=(\d+)", req.url)
                hits.append(("request-url", m.group(1) if m else None, req.url[:130]))

        page.on("request", on_request)

        await page.goto(DEALER_URL, wait_until="domcontentloaded", timeout=30000)
        await asyncio.sleep(2)
        for t in ["Einverstanden", "Alle akzeptieren", "Zustimmen", "Accept all"]:
            try:
                await page.click(f"text={t}", timeout=1500)
                break
            except Exception:
                continue
        await asyncio.sleep(4)   # let background traffic finish

        print(f"=== OPTION C: network requests mentioning customerId ===")
        print(f"Found {len(hits)} matching requests\n")
        for kind, val, url in hits[:10]:
            print(f"  value={val}")
            print(f"  url={url}\n")

        # Also: re-check the HTML now, AFTER all traffic settled, as a control
        html = await page.content()
        m = re.search(r'"customerId":"(\d+)"', html)
        print(f"=== Control: regex on HTML after full settle ===")
        print(f"  {'FOUND: ' + m.group(1) if m else 'still not found'}")

        await asyncio.sleep(3)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
