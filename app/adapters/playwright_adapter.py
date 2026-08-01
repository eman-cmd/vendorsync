"""
Adapter for a vendor that does NOT expose an API -- provisioning happens by
driving the vendor's web admin panel with Playwright. This mirrors the job's
"automate vendor portals using Playwright for applications that do not
provide APIs" responsibility.

Behind the same BaseAdapter interface as ApiVendorAdapter -- callers of
provision_user() don't need to know or care which adapter type they're using.
"""
from typing import Optional, Dict, Any
import httpx
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError

from app.adapters.base import BaseAdapter


class PlaywrightVendorAdapter(BaseAdapter):
    vendor_name = "browser_vendor"

    def __init__(self, base_url: str = "http://localhost:9002", username: str = "admin", password: str = "password123"):
        self.base_url = base_url.rstrip("/")
        self.username = username
        self.password = password

    async def get_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        # This particular fake vendor happens to expose a read-only JSON
        # endpoint for verification. A real API-less vendor would instead
        # require Playwright to navigate to a search page and scrape the
        # result -- that version is noted in the README as a stretch goal.
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{self.base_url}/users/{user_id}")
            if resp.status_code == 404:
                return None
            resp.raise_for_status()
            body = resp.json()
            return body.get("user")

    async def create_user(self, user_id: str, email: str, full_name: str) -> Dict[str, Any]:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            try:
                await self._login(page)
                await page.goto(f"{self.base_url}/users/new", timeout=10_000)
                await page.fill('input[name="user_id"]', user_id)
                await page.fill('input[name="email"]', email)
                await page.fill('input[name="full_name"]', full_name)
                await page.click('button[type="submit"]')

                # Wait for either the success or error message to render
                await page.wait_for_selector("p", timeout=5_000)
                message_el = await page.query_selector("p")
                message_text = await message_el.inner_text() if message_el else ""

                if "created" not in message_text.lower():
                    raise RuntimeError(f"Vendor portal did not confirm creation: {message_text}")

                return {"user_id": user_id, "email": email, "full_name": full_name, "vendor_message": message_text}
            except PlaywrightTimeoutError as e:
                raise RuntimeError(f"Timed out interacting with vendor portal: {e}")
            finally:
                await browser.close()

    async def update_user(self, user_id: str, **fields) -> Dict[str, Any]:
        # Not implemented for this fake vendor -- the demo web app has no
        # edit form. Left here to satisfy the BaseAdapter interface and to
        # show where you'd add it for a real vendor.
        raise NotImplementedError("Fake vendor web app has no edit form yet")

    async def delete_user(self, user_id: str) -> None:
        raise NotImplementedError("Fake vendor web app has no delete flow yet")

    async def _login(self, page) -> None:
        await page.goto(f"{self.base_url}/login", timeout=10_000)
        await page.fill('input[name="username"]', self.username)
        await page.fill('input[name="password"]', self.password)
        await page.click('button[type="submit"]')
        await page.wait_for_load_state("networkidle")
