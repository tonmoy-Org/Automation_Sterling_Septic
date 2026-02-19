import asyncio
from datetime import datetime
from playwright.async_api import async_playwright


class OnlineRMECheckLockedStatus:
    def __init__(self):
        self.base_url = "https://www.onlinerme.com"
        self.username = "AhmedA"
        self.password = "Advertising1!"
        self.target_address = "6403 Pioneer WAY E"

    def log_info(self, message):
        print(f"ℹ️  {message}")

    def log_success(self, message):
        print(f"✅ {message}")

    def log_debug(self, message):
        print(f"🔍 {message}")

    def log_error(self, message):
        print(f"❌ {message}")

    async def login(self, page):
        await page.goto(f"{self.base_url}/login.aspx", wait_until="networkidle")
        await page.fill('input[name="txtUsername"]', self.username)
        await page.fill('input[name="txtPassword"]', self.password)
        await page.click('input[name="btnSubmit"]')
        await page.wait_for_load_state("networkidle")
        self.log_success("Logged in successfully")

    async def open_work_history(self, page):
        await page.goto(
            f"{self.base_url}/MainMenu.aspx?intMenuType=4&Locked=0&type=OM",
            wait_until="networkidle"
        )
        await page.wait_for_selector("#ctl02_DataGridOMhistory")
        self.log_success("Work History opened")

    async def select_locked_reports(self, page):
        self.log_info("Selecting Locked Reports")
        await page.select_option("#ctl02_drpViewing", value="True")
        await page.wait_for_load_state("networkidle")
        await page.wait_for_selector("#ctl02_DataGridOMhistory")
        self.log_success("Locked Reports loaded")

    async def check_address_locked(self, page):
        self.log_info(f"Searching for address: {self.target_address}")
        await page.wait_for_selector("#ctl02_DataGridOMhistory")
        rows = await page.locator("#ctl02_DataGridOMhistory tr").all()
        self.log_info(f"Found {len(rows)} rows")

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

        self.log_error("Address not found in locked reports")
        return {"status": "", "finalized_date": ""}

    async def run(self):
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=False, slow_mo=200)
            page = await browser.new_page()
            await page.set_viewport_size({"width": 1280, "height": 800})
            try:
                await self.login(page)
                await self.open_work_history(page)
                await self.select_locked_reports(page)
                result = await self.check_address_locked(page)
                self.log_success(f"Final Result: {result}")
                return result
            finally:
                await asyncio.sleep(2)
                await browser.close()
                self.log_success("Browser closed")


asyncio.run(OnlineRMECheckLockedStatus().run())
