import asyncio
import json
from playwright.async_api import async_playwright


class OnlineRMESepticUpdater:
    def __init__(self):
        self.base_url = "https://www.onlinerme.com"
        self.username = "AhmedA"
        self.password = "Advertising1!"
        self.target_address = "12411 133RD AVE E"
        self.output_file = "updatecomponent.json"

        self.target_sort_order = "12"
        self.update_data = {
            "category": "Aerobic Treatment Unit",
            "component": "ATU",
            "manufacturer": "Aquapoint, Inc.",
            "model": "Bioclere 24/20-1600",
            "customLabel": "xyz UPDATED - MODIFIED Tanvir"
        }

    # ---------------- LOGIN ----------------
    async def login(self, page):
        await page.goto(f"{self.base_url}/login.aspx", wait_until="networkidle")
        await page.fill('input[name="txtUsername"]', self.username)
        await page.fill('input[name="txtPassword"]', self.password)
        await page.click('input[name="btnSubmit"]')
        await page.wait_for_load_state("networkidle")

    # ---------------- WORK HISTORY ----------------
    async def open_work_history(self, page):
        await page.goto(
            f"{self.base_url}/MainMenu.aspx?intMenuType=4&Locked=0&type=OM",
            wait_until="networkidle"
        )
        await page.wait_for_selector("#ctl02_DataGridOMhistory")

    async def open_target_record(self, page):
        rows = await page.locator("#ctl02_DataGridOMhistory tr").all()
        for row in rows[1:]:
            cells = await row.locator("td").all()
            if len(cells) < 11:
                continue
            address = (await cells[7].text_content() or "").strip()
            if self.target_address.lower() in address.lower():
                async with page.expect_navigation():
                    await cells[10].locator("input").click()
                await page.wait_for_load_state("networkidle")
                return
        raise Exception("Target address not found")

    # ---------------- SEPTIC COMPONENTS ----------------
    async def open_septic_components(self, page):
        await page.locator('#leftmenu a:has-text("Septic Components")').click()
        await page.wait_for_selector("#ctl02_DataGridComponents")

    # ---------------- UTILITY ----------------
    async def get_dropdown_value(self, page, selector):
        try:
            selected = page.locator(f"{selector} option[selected]")
            if await selected.count() > 0:
                return (await selected.text_content()).strip()
            first_option = page.locator(f"{selector} option").first
            return (await first_option.text_content()).strip() if await first_option.count() > 0 else ""
        except:
            return ""

    async def select_dropdown_option(self, page, selector, label, wait_time=1):
        try:
            await page.select_option(selector, label=label)
            await asyncio.sleep(wait_time)
        except:
            pass

    # ---------------- EDIT COMPONENT ----------------
    async def edit_component_by_sort_order(self, page):
        rows = await page.locator("#ctl02_DataGridComponents tr").all()
        for row in rows[1:]:
            cells = await row.locator("td").all()
            if len(cells) < 8:
                continue
            sort_order = (await cells[7].text_content()).strip()
            if sort_order != self.target_sort_order:
                continue

            async with page.expect_navigation():
                await cells[0].locator("a").click()
            await page.wait_for_selector("#ctl02_txtUserLabel", timeout=10000)

            # Category
            current_category = await self.get_dropdown_value(page, "#ctl02_drpComponent")
            if current_category != self.update_data["category"]:
                await self.select_dropdown_option(page, "#ctl02_drpComponent", self.update_data["category"], 2)

            # Component type
            component_selectors = ["#ctl02_drpComponentType", "#ctl02_drpSepticComponentType", "#ctl02_drpType"]
            for selector in component_selectors:
                if await page.locator(selector).count() > 0:
                    current_component = await self.get_dropdown_value(page, selector)
                    if current_component != self.update_data["component"]:
                        await self.select_dropdown_option(page, selector, self.update_data["component"], 1)
                    break

            # Manufacturer
            current_manufacturer = await self.get_dropdown_value(page, "#ctl02_drpManufacturer")
            if current_manufacturer != self.update_data["manufacturer"]:
                await self.select_dropdown_option(page, "#ctl02_drpManufacturer", self.update_data["manufacturer"], 1)

            # Model
            current_model = await self.get_dropdown_value(page, "#ctl02_drpModel")
            if current_model != self.update_data["model"]:
                await self.select_dropdown_option(page, "#ctl02_drpModel", self.update_data["model"], 1)

            # Custom Label
            await page.fill("#ctl02_txtUserLabel", self.update_data["customLabel"])

            # Update
            try:
                async with page.expect_navigation(timeout=10000):
                    await page.click("#ctl02_btnAddComponent")
            except:
                await page.click("#ctl02_btnAddComponent")
                await asyncio.sleep(2)
            return
        raise Exception("SortOrder not found")

    # ---------------- SCRAPE COMPONENTS ----------------
    async def scrape_components_table(self, page):
        await page.locator('#leftmenu a:has-text("Septic Components")').click()
        await page.wait_for_selector("#ctl02_DataGridComponents")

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
                await self.edit_component_by_sort_order(page)
                await self.scrape_components_table(page)
            finally:
                await asyncio.sleep(2)
                await browser.close()


# ▶ RUN
asyncio.run(OnlineRMESepticUpdater().run())
