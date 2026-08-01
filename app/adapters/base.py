"""
BaseAdapter defines the contract every vendor integration must follow,
whether it talks to a real REST API or drives a browser with Playwright.
This is the "adapter registry pattern" referenced in the job description:
one consistent interface, many interchangeable implementations.
"""
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any


class VendorUserNotFound(Exception):
    pass


class BaseAdapter(ABC):
    """Every vendor adapter (API-based or browser-based) implements this interface."""

    vendor_name: str = "base"

    @abstractmethod
    async def get_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Return the user record if it exists, else None.
        This is what makes Read-Before-Write possible."""
        raise NotImplementedError

    @abstractmethod
    async def create_user(self, user_id: str, email: str, full_name: str) -> Dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def update_user(self, user_id: str, **fields) -> Dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    async def delete_user(self, user_id: str) -> None:
        raise NotImplementedError

    async def provision_user(self, user_id: str, email: str, full_name: str) -> Dict[str, Any]:
        """
        Read-Before-Write: check if the user already exists before creating.
        This is the shared logic every adapter gets for free by inheriting
        from BaseAdapter -- individual adapters only need to implement the
        four primitives above.
        """
        existing = await self.get_user(user_id)
        if existing is not None:
            return {"status": "skipped_duplicate", "detail": f"User {user_id} already exists in {self.vendor_name}"}

        created = await self.create_user(user_id, email, full_name)
        return {"status": "success", "detail": f"User {user_id} created in {self.vendor_name}", "data": created}
