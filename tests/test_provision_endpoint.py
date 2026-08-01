"""
Integration-style tests for the /provision endpoint itself, using an
in-memory sqlite DB (fast, no Postgres needed for CI) and a fully mocked
adapter registry so we don't need real vendor services running.
"""
import pytest
from httpx import AsyncClient, ASGITransport

from app import main as main_module
from app.adapters.base import BaseAdapter
from app.database import init_db


@pytest.fixture(autouse=True)
async def _init_database():
    """ASGITransport doesn't send lifespan startup events by default, so we
    initialize the DB schema directly before each test instead of relying
    on the app's @app.on_event('startup') hook."""
    await init_db()


class FakeAlwaysNewAdapter(BaseAdapter):
    vendor_name = "fake_vendor"

    async def get_user(self, user_id):
        return None

    async def create_user(self, user_id, email, full_name):
        return {"user_id": user_id, "email": email, "full_name": full_name}

    async def update_user(self, user_id, **fields):
        return {}

    async def delete_user(self, user_id):
        return None


class FakeAlreadyExistsAdapter(BaseAdapter):
    vendor_name = "fake_vendor_existing"

    async def get_user(self, user_id):
        return {"user_id": user_id}

    async def create_user(self, user_id, email, full_name):
        raise AssertionError("create_user should not be called for an existing user")

    async def update_user(self, user_id, **fields):
        return {}

    async def delete_user(self, user_id):
        return None


@pytest.fixture(autouse=True)
def patch_registry(monkeypatch):
    monkeypatch.setitem(main_module.ADAPTER_REGISTRY, "fake_vendor", FakeAlwaysNewAdapter())
    monkeypatch.setitem(main_module.ADAPTER_REGISTRY, "fake_vendor_existing", FakeAlreadyExistsAdapter())


@pytest.mark.asyncio
async def test_provision_new_user_success():
    transport = ASGITransport(app=main_module.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/provision/fake_vendor/users",
            json={"user_id": "u1", "email": "u1@example.com", "full_name": "User One"},
        )
    assert resp.status_code == 200
    assert resp.json()["status"] == "success"


@pytest.mark.asyncio
async def test_provision_duplicate_user_is_skipped():
    transport = ASGITransport(app=main_module.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/provision/fake_vendor_existing/users",
            json={"user_id": "u2", "email": "u2@example.com", "full_name": "User Two"},
        )
    assert resp.status_code == 200
    assert resp.json()["status"] == "skipped_duplicate"


@pytest.mark.asyncio
async def test_provision_unknown_vendor_returns_404():
    transport = ASGITransport(app=main_module.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/provision/nonexistent_vendor/users",
            json={"user_id": "u3", "email": "u3@example.com", "full_name": "User Three"},
        )
    assert resp.status_code == 404
