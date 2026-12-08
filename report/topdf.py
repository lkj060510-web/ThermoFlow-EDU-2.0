import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        pg = await b.new_page(); await pg.goto("file:///home/user/tfedu/report/report.html"); await pg.wait_for_timeout(1500)
        await pg.pdf(path="/home/user/tfedu/report/ThermoFlow2_Report.pdf", format="A4", print_background=True, display_header_footer=True,
                     header_template="<div></div>", footer_template='<div style="font-size:8px;width:100%;text-align:center;color:#666">ThermoFlow-EDU 2.0 기술 보고서 · <span class="pageNumber"></span> / <span class="totalPages"></span></div>',
                     margin={"top": "16mm", "bottom": "16mm", "left": "15mm", "right": "15mm"})
        await b.close()
asyncio.run(main())
