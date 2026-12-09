import asyncio
from playwright.async_api import async_playwright
U = "https://github.com/lkj060510-web/ThermoFlow-EDU-2.0"
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
        pg = await b.new_page(viewport={"width": 1400, "height": 1000}, device_scale_factor=1.5)
        for path, name in [("", "gh_repo"), ("/pulls?q=is%3Apr+is%3Aclosed", "gh_prs"), ("/issues?q=is%3Aissue", "gh_issues"), ("/branches/all", "gh_branches")]:
            try:
                await pg.goto(U + path, timeout=45000); await pg.wait_for_timeout(2500)
                await pg.screenshot(path=f"cap/{name}.png"); print("ok", name)
            except Exception as e: print("fail", name, e)
        await b.close()
asyncio.run(main())
