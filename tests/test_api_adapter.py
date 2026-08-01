"""
Tests for ApiVendorAdapter. Uses respx to mock the httpx calls so tests run
fast and don't require the fake_vendor_api service to be running.

Install: pip install respx
"""
import pytest
import httpx
import respx

from app.adapters.api_adapter import ApiVendorAdapter

BASE_URL = "http://fake-vendor.test"


@pytest.mark.asyncio
@respx.mock
async def test_get_user_returns_none_when_not_found():
    respx.get(f"{BASE_URL}/users/u123").mock(return_value=httpx.Response(404))
    adapter = ApiVendorAdapter(base_url=BASE_URL)

    result = await adapter.get_user("u123")

    assert result is None


@pytest.mark.asyncio
@respx.mock
async def test_get_user_returns_data_when_found():
    respx.get(f"{BASE_URL}/users/u123").mock(
        return_value=httpx.Response(200, json={"user_id": "u123", "email": "a@b.com", "full_name": "A B"})
    )
    adapter = ApiVendorAdapter(base_url=BASE_URL)

    result = await adapter.get_user("u123")

    assert result["user_id"] == "u123"


@pytest.mark.asyncio
@respx.mock
async def test_create_user_success():
    respx.post(f"{BASE_URL}/users").mock(
        return_value=httpx.Response(200, json={"user_id": "u123", "email": "a@b.com", "full_name": "A B"})
    )
    adapter = ApiVendorAdapter(base_url=BASE_URL)

    result = await adapter.create_user("u123", "a@b.com", "A B")

    assert result["user_id"] == "u123"


@pytest.mark.asyncio
@respx.mock
async def test_provision_user_skips_duplicate():
    """Read-Before-Write: if get_user finds an existing user, create_user
    should never be called."""
    respx.get(f"{BASE_URL}/users/u123").mock(
        return_value=httpx.Response(200, json={"user_id": "u123", "email": "a@b.com", "full_name": "A B"})
    )
    create_route = respx.post(f"{BASE_URL}/users").mock(return_value=httpx.Response(200, json={}))

    adapter = ApiVendorAdapter(base_url=BASE_URL)
    result = await adapter.provision_user("u123", "a@b.com", "A B")

    assert result["status"] == "skipped_duplicate"
    assert create_route.call_count == 0


@pytest.mark.asyncio
@respx.mock
async def test_create_user_raises_on_server_error():
    """Failure scenario: vendor API returns 500, adapter should surface it
    rather than silently swallowing the error."""
    respx.get(f"{BASE_URL}/users/u123").mock(return_value=httpx.Response(404))
    respx.post(f"{BASE_URL}/users").mock(return_value=httpx.Response(500))

    adapter = ApiVendorAdapter(base_url=BASE_URL)

    with pytest.raises(httpx.HTTPStatusError):
        await adapter.provision_user("u123", "a@b.com", "A B")
