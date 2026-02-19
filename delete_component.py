import asyncio
import json
from playwright.async_api import async_playwright

class OnlineRMEDeleteComponent:
    def __init__(self):
        self.base_url = "https://www.onlinerme.com"
        self.username = "AhmedA"
        self.password = "Advertising1!"
        self.target_address = "12411 133RD AVE E"
        self.output_file = "deleted_components.json"
        self.target_sort_order = "12"  # sortOrder to delete

    # ---------------- LOGIN ----------------
    async def login(self, page):
        await page.goto(f"{self.base_url}/login.aspx", wait_until="networkidle")
        await page.fill('input[name="txtUsername"]', self.username)
        await page.fill('input[name="txtPassword"]', self.password)
        await page.click('input[name="btnSubmit"]')
        await page.wait_for_load_state("networkidle")
        print("[INFO] Logged in successfully.")

    # ---------------- OPEN WORK HISTORY ----------------
    async def open_work_history(self, page):
        await page.goto(
            f"{self.base_url}/MainMenu.aspx?intMenuType=4&Locked=0&type=OM",
            wait_until="networkidle"
        )
        await page.wait_for_selector("#ctl02_DataGridOMhistory")
        print("[INFO] Work history page opened.")

    async def open_target_record(self, page):
        rows = await page.locator("#ctl02_DataGridOMhistory tr").all()
        for row_index, row in enumerate(rows[1:], start=1):
            cells = await row.locator("td").all()
            if len(cells) < 11:
                continue
            address = (await cells[7].text_content() or "").strip()
            if self.target_address.lower() in address.lower():
                async with page.expect_navigation():
                    await cells[10].locator("input").click()
                await page.wait_for_load_state("networkidle")
                print(f"[INFO] Target address found at row {row_index}, opened record.")
                return
        raise Exception("Target address not found")

    # ---------------- OPEN SEPTIC COMPONENTS ----------------
    async def open_septic_components(self, page):
        await page.locator('#leftmenu a:has-text("Septic Components")').click()
        await page.wait_for_selector("#ctl02_DataGridComponents")
        print("[INFO] Septic Components page opened.")

    # ---------------- DELETE COMPONENT ----------------
    async def delete_component(self, page):
        rows = await page.locator("#ctl02_DataGridComponents tr").all()
        for row_index, row in enumerate(rows[1:], start=1):
            cells = await row.locator("td").all()
            if len(cells) < 9:
                continue
            sort_order = (await cells[7].text_content()).strip()
            if sort_order != self.target_sort_order:
                continue

            print(f"[INFO] Found sortOrder {sort_order} at row {row_index}, deleting...")

            delete_link = await cells[8].locator("a:has(img[src*='btnDel.gif'])").get_attribute("href")
            if delete_link and delete_link.startswith("javascript:__doPostBack"):
                # Parse __doPostBack arguments
                parts = delete_link[len("javascript:__doPostBack("):-1]  # remove javascript:__doPostBack( and trailing )
                arg1, arg2 = [p.strip("'\"") for p in parts.split(",")]
                # Execute postback directly in the page
                await page.evaluate(f"__doPostBack('{arg1}','{arg2}')")
                print(f"[INFO] Delete executed for sortOrder {sort_order}")
                await asyncio.sleep(2)  # wait for table to refresh
            return
        print(f"[WARNING] SortOrder {self.target_sort_order} not found in table.")
        raise Exception("SortOrder not found")

    # ---------------- SCRAPE COMPONENTS ----------------
    async def scrape_components_table(self, page):
        await page.locator('#leftmenu a:has-text("Septic Components")').click()
        await page.wait_for_selector("#ctl02_DataGridComponents")
        print("[INFO] Scraping components table...")

        rows = await page.locator("#ctl02_DataGridComponents tr").all()
        data = []

        def clean(text):
            return text.strip() if text and text.strip() != "\xa0" else None

        for row in rows[1:]:
            cells = await row.locator("td").all()
            if len(cells) < 8:
                continue
            record = {
                "component": clean(await cells[1].text_content()),
                "userDefinedLabel": clean(await cells[2].text_content()),
                "manufacturer": clean(await cells[3].text_content()),
                "model": clean(await cells[4].text_content()),
                "serial": clean(await cells[5].text_content()),
                "tankSize": clean(await cells[6].text_content()),
                "sortOrder": clean(await cells[7].text_content())
            }
            data.append(record)

        with open(self.output_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        print(f"[INFO] Components table scraped and saved to '{self.output_file}'.")

    # ---------------- RUN ----------------
    async def run(self):
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False, slow_mo=200)
            page = await browser.new_page()
            await page.set_viewport_size({"width": 1280, "height": 800})
            try:
                await self.login(page)
                await self.open_work_history(page)
                await self.open_target_record(page)
                await self.open_septic_components(page)
                await self.delete_component(page)
                await self.scrape_components_table(page)
            finally:
                await asyncio.sleep(2)
                await browser.close()
                print("[INFO] Browser closed.")

# ▶ RUN
asyncio.run(OnlineRMEDeleteComponent().run())
