import asyncio
from datetime import datetime
from playwright.async_api import async_playwright


class OnlineRMECheckStatus:
    def __init__(self):
        self.base_url = "https://www.onlinerme.com"
        self.username = "AhmedA"
        self.password = "Advertising1!"
        self.target_address = "6403 Pioneer WAY E"

    # ----- Logging helpers -----
    def log_info(self, message):
        print(f"ℹ️  {message}")

    def log_success(self, message):
        print(f"✅ {message}")

    def log_debug(self, message):
        print(f"🔍 {message}")

    def log_error(self, message):
        print(f"❌ {message}")

    # ----- Login -----
    async def login(self, page):
        await page.goto(f"{self.base_url}/login.aspx", wait_until="networkidle")
        await page.fill('input[name="txtUsername"]', self.username)
        await page.fill('input[name="txtPassword"]', self.password)
        await page.click('input[name="btnSubmit"]')
        await page.wait_for_load_state("networkidle")
        self.log_success("Logged in successfully")

    # ----- Open Work History -----
    async def open_work_history(self, page):
        await page.goto(
            f"{self.base_url}/MainMenu.aspx?intMenuType=4&Locked=0&type=OM",
            wait_until="networkidle"
        )
        await page.wait_for_selector("#ctl02_DataGridOMhistory")
        self.log_success("Work History opened")

    # ----- Select Locked Reports -----
    async def select_locked_reports(self, page):
        self.log_info("Selecting Locked Reports")
        await page.select_option("#ctl02_drpViewing", value="True")
        await page.wait_for_load_state("networkidle")
        await page.wait_for_selector("#ctl02_DataGridOMhistory")
        self.log_success("Locked Reports loaded")

    # ----- Check Locked Reports -----
    async def check_locked_reports(self, page):
        self.log_info(f"Searching Locked Reports for address: {self.target_address}")
        rows = await page.locator("#ctl02_DataGridOMhistory tr").all()
        self.log_info(f"Found {len(rows)} rows in Locked Reports")

        for row in rows[1:]:
            cells = await row.locator("td").all()
            if len(cells) >= 8:
                address = (await cells[6].text_content() or "").strip()
                self.log_debug(address)
                if self.target_address.lower() in address.lower():
                    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    self.log_success(f"Address LOCKED → {address}")
                    return {
                        "status": "LOCKED",
                        "finalized_by": "Automation",
                        "finalized_by_email": "automation@sterling-septic.com",
                        "finalized_date": current_time
                    }

        self.log_info("Address not found in Locked Reports")
        return None

    # ----- Open Discarded Reports -----
    async def open_discarded_reports(self, page):
        self.log_info("Opening Discarded Reports")
        await page.click('div.SMChild >> text=Discarded Reports')  # click the menu
        await page.wait_for_selector("#ctl02_DataGridDeletedHistory")
        await asyncio.sleep(2)  # wait for table to fully render
        self.log_success("Discarded Reports loaded")

    # ----- Check Discarded Reports -----
    async def check_discarded_reports(self, page):
        self.log_info(f"Searching Discarded Reports for address: {self.target_address}")
        rows = await page.locator("#ctl02_DataGridDeletedHistory tr").all()
        self.log_info(f"Found {len(rows)} rows in Discarded Reports")

        for row in rows[2:]:  # skip header rows
            cells = await row.locator("td").all()
            if len(cells) >= 5:
                address = (await cells[4].text_content() or "").strip()
                self.log_debug(address)
                if self.target_address.lower() in address.lower():
                    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    self.log_success(f"Address DELETED → {address}")
                    return {
                        "status": "DELETED",
                        "finalized_by": "Automation",
                        "finalized_by_email": "automation@sterling-septic.com",
                        "finalized_date": current_time
                    }

        self.log_info("Address not found in Discarded Reports")
        return {"status": "", "finalized_date": ""}

    # ----- Run automation -----
    async def run(self):
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False, slow_mo=200)
            page = await browser.new_page()
            await page.set_viewport_size({"width": 1280, "height": 800})
            try:
                await self.login(page)
                await self.open_work_history(page)
                await self.select_locked_reports(page)

                # Check Locked first
                result = await self.check_locked_reports(page)
                if result:
                    self.log_success(f"Final Result: {result}")
                    return result

                # If not locked, check Discarded Reports
                await self.open_discarded_reports(page)
                result = await self.check_discarded_reports(page)
                self.log_success(f"Final Result: {result}")
                return result

            finally:
                await asyncio.sleep(2)
                await browser.close()
                self.log_success("Browser closed")


asyncio.run(OnlineRMECheckStatus().run())
