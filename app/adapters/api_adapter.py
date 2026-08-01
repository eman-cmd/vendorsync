"""
Adapter for a vendor that DOES expose a REST API.
Talks to the fake_vendor_api service (see /fake_vendor_api) via httpx.AsyncClient.
"""
from typing import Optional, Dict, Any
import httpx

from app.adapters.base import BaseAdapter


class ApiVendorAdapter(BaseAdapter):
    vendor_name = "api_vendor"

    def __init__(self, base_url: str = "http://localhost:9001"):
        self.base_url = base_url.rstrip("/")

    async def get_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{self.base_url}/users/{user_id}")
            if resp.status_code == 404:
                return None
            resp.raise_for_status()
            return resp.json()

    async def create_user(self, user_id: str, email: str, full_name: str) -> Dict[str, Any]:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.base_url}/users",
                json={"user_id": user_id, "email": email, "full_name": full_name},
            )
            resp.raise_for_status()
            return resp.json()

    async def update_user(self, user_id: str, **fields) -> Dict[str, Any]:
        async with httpx.AsyncClient() as client:
            resp = await client.put(f"{self.base_url}/users/{user_id}", json=fields)
            resp.raise_for_status()
            return resp.json()

    async def delete_user(self, user_id: str) -> None:
        async with httpx.AsyncClient() as client:
            resp = await client.delete(f"{self.base_url}/users/{user_id}")
            resp.raise_for_status()
