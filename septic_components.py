import asyncio
import json
from playwright.async_api import async_playwright

class OnlineRMESepticScraper:
    def __init__(self):
        self.base_url = "https://www.onlinerme.com"
        self.username = "AhmedA"
        self.password = "Advertising1!"
        self.target_address = "12411 133RD AVE E"
        self.output_file = "septic_components.json"

    async def login(self, page):
        print("🔐 Logging in...")
        await page.goto(f"{self.base_url}/login.aspx", wait_until="networkidle")
        await page.fill('input[name="txtUsername"]', self.username)
        await page.fill('input[name="txtPassword"]', self.password)
        await page.click('input[name="btnSubmit"]')
        await page.wait_for_load_state("networkidle")
        print("✅ Login successful")

    async def navigate_to_work_history(self, page):
        print("📄 Opening Work History...")
        url = f"{self.base_url}/MainMenu.aspx?intMenuType=4&Locked=0&type=OM"
        await page.goto(url, wait_until="networkidle")
        await page.wait_for_selector("#ctl02_DataGridOMhistory", timeout=15000)
        print("✅ Work History loaded")

    async def click_edit_for_target(self, page):
        print(f"🔍 Searching address: {self.target_address}")
        rows = await page.locator("#ctl02_DataGridOMhistory tr").all()

        for row in rows[1:]:
            cells = await row.locator("td").all()
            if len(cells) < 11:
                continue

            address = (await cells[7].text_content() or "").strip()
            if self.target_address.lower() in address.lower():
                print(f"✅ Found address: {address}")
                edit_btn = row.locator("td:nth-child(11) input")
                async with page.expect_navigation():
                    await edit_btn.click()
                await page.wait_for_load_state("networkidle")
                return True

        print("❌ Address not found")
        return False

    async def open_septic_components(self, page):
        print("🧭 Navigating to Septic Components...")
        await page.wait_for_selector("#leftmenu", timeout=10000)

        septic_link = page.locator('#leftmenu a:has-text("Septic Components")')
        await septic_link.click()
        await page.wait_for_load_state("networkidle")
        await page.wait_for_selector("#ctl02_drpComponent")
        print("✅ Septic Components page opened")

    async def scrape_components(self, page):
        print("📦 Scraping components (Category → Component → Manufacturer → Model)...")
        result = {}

        category_sel = "#ctl02_drpComponent"
        component_sel = "#ctl02_drpComponentType"
        manufacturer_sel = "#ctl02_drpManufacturer"
        model_sel = "#ctl02_drpModel"

        categories = await page.locator(f"{category_sel} option").all()

        for cat in categories:
            cat_value = await cat.get_attribute("value")
            cat_name = (await cat.text_content()).strip()
            if not cat_value:
                continue

            print(f"\n📁 Category: {cat_name}")
            await page.select_option(category_sel, cat_value)

            await page.wait_for_function(
                "document.getElementById('ctl02_drpComponentType').disabled === false"
            )

            result[cat_name] = {}

            components = await page.locator(f"{component_sel} option").all()

            for comp in components:
                comp_value = await comp.get_attribute("value")
                comp_name = (await comp.text_content()).strip()
                if not comp_value:
                    continue

                print(f"  🔹 Component: {comp_name}")
                await page.select_option(component_sel, comp_value)
                await page.wait_for_timeout(800)

                result[cat_name][comp_name] = {}

                manufacturers = await page.locator(f"{manufacturer_sel} option").all()

                for m in manufacturers:
                    m_value = await m.get_attribute("value")
                    m_name = (await m.text_content()).strip()
                    if not m_value:
                        continue

                    print(f"    🏭 Manufacturer: {m_name}")
                    await page.select_option(manufacturer_sel, m_value)

                    # wait for models to load after postback
                    await page.wait_for_timeout(800)

                    models = []
                    model_options = await page.locator(f"{model_sel} option").all()

                    for model in model_options:
                        model_value = await model.get_attribute("value")
                        model_name = (await model.text_content()).strip()
                        if not model_value:
                            continue

                        models.append({
                            "id": model_value,
                            "name": model_name
                        })

                    result[cat_name][comp_name][m_name] = {
                        "id": m_value,
                        "models": models
                    }

        with open(self.output_file, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)

        print(f"\n✅ Data saved to {self.output_file}")

    async def run(self):
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False, slow_mo=300)
            context = await browser.new_context(viewport={"width": 1366, "height": 900})
            page = await context.new_page()

            await self.login(page)
            await self.navigate_to_work_history(page)

            if await self.click_edit_for_target(page):
                await self.open_septic_components(page)
                await self.scrape_components(page)

            print("🕒 Keeping browser open for 10 seconds...")
            await asyncio.sleep(10)
            await browser.close()

# ▶ RUN
asyncio.run(OnlineRMESepticScraper().run())
