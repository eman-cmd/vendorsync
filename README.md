# VendorSync — Automated User Provisioning Bridge

A small SCIM-style provisioning service, built to practice the exact stack used by
production identity-integration bridges: **FastAPI + async SQLAlchemy + PostgreSQL +
Playwright + pytest**.

## What it does

Provisions users into third-party "vendor" systems through a single unified API,
regardless of whether the vendor exposes a REST API or only a web admin panel with
no API at all. This mirrors a real integration-engineering problem: some SaaS vendors
give you an API, some don't, and your system needs to treat both the same way from
the caller's perspective.

## Architecture

```
Client --> POST /provision/{vendor}/users --> Adapter Registry --> BaseAdapter
                                                                       |
                                              +------------------------+------------------------+
                                              |                                                  |
                                       ApiVendorAdapter                              PlaywrightVendorAdapter
                                       (httpx -> REST API)                          (Playwright -> browser automation)
                                              |                                                  |
                                       fake_vendor_api                                   fake_vendor_web
                                       (has an API)                                      (no API, HTML forms only)
```

Every adapter implements the same `BaseAdapter` interface: `get_user`, `create_user`,
`update_user`, `delete_user`. The shared `provision_user()` method on the base class
implements **Read-Before-Write**: it always calls `get_user()` first and skips
creation if the user already exists, regardless of which adapter is used.

Every provisioning attempt (success, failure, or skipped-duplicate) is written to an
`AuditLog` table via async SQLAlchemy.

## Project structure

```
vendorsync/
├── app/
│   ├── main.py              # FastAPI app, /provision endpoint, adapter registry
│   ├── database.py          # Async SQLAlchemy engine/session setup
│   ├── models.py            # AuditLog model
│   ├── schemas.py           # Pydantic request/response models
│   └── adapters/
│       ├── base.py          # BaseAdapter (abstract) + Read-Before-Write logic
│       ├── api_adapter.py   # Adapter for a vendor WITH a REST API
│       └── playwright_adapter.py  # Adapter for a vendor with NO API
├── fake_vendor_api/         # Standalone FastAPI app simulating a vendor with an API
├── fake_vendor_web/         # Standalone Flask app simulating a vendor with no API
├── tests/
│   ├── test_api_adapter.py         # Unit tests, httpx calls mocked via respx
│   └── test_provision_endpoint.py  # Endpoint tests, adapters swapped for fakes
├── requirements.txt
├── docker-compose.yml
└── pytest.ini
```

## Running locally

### 1. Install dependencies
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
pip install respx email-validator   # test-only extras
```

### 2. Set up your database
For quick local testing without Docker, use SQLite:
```bash
echo "DATABASE_URL=sqlite+aiosqlite:///./vendorsync.db" > .env
```
For Postgres (matches production usage), start it via Docker Compose:
```bash
docker-compose up -d db
echo "DATABASE_URL=postgresql+asyncpg://vendorsync:vendorsync@localhost:5432/vendorsync" > .env
```

### 3. Run the services (three terminals)
```bash
# Terminal 1 — the main provisioning bridge
uvicorn app.main:app --port 9000 --reload

# Terminal 2 — fake vendor WITH an API
uvicorn fake_vendor_api.main:app --port 9001 --reload

# Terminal 3 — fake vendor with NO API (browser-driven)
python fake_vendor_web/main.py
```

### 4. Try it
```bash
# Provision into the API-based vendor
curl -X POST http://localhost:9000/provision/api_vendor/users \
  -H "Content-Type: application/json" \
  -d '{"user_id":"u1","email":"u1@example.com","full_name":"User One"}'

# Run it again -- should be skipped as a duplicate
curl -X POST http://localhost:9000/provision/api_vendor/users \
  -H "Content-Type: application/json" \
  -d '{"user_id":"u1","email":"u1@example.com","full_name":"User One"}'

# Provision into the browser-driven vendor
curl -X POST http://localhost:9000/provision/browser_vendor/users \
  -H "Content-Type: application/json" \
  -d '{"user_id":"u2","email":"u2@example.com","full_name":"User Two"}'
```

## Running tests
```bash
pytest -v
```
Covers: successful provisioning, duplicate-skip behavior (Read-Before-Write),
unknown-vendor handling, and a simulated vendor-API failure.

## Adding a new vendor adapter

1. Create a new class in `app/adapters/` that subclasses `BaseAdapter` and implements
   `get_user`, `create_user`, `update_user`, `delete_user`.
2. Register it in `ADAPTER_REGISTRY` in `app/main.py`.

No other code needs to change — this is the point of the adapter registry pattern.

## What's simplified vs. a real production system

- No authentication on the `/provision` endpoint itself (a real system would sit
  behind Entra ID / OIDC auth).
- `Base.metadata.create_all()` is used instead of Alembic migrations.
- The Playwright adapter's `get_user` cheats slightly by using a JSON endpoint on the
  fake vendor for verification, since a *truly* API-less vendor would require scraping
  a search results page instead. That's a natural next step to add.
- Only one browser-driven vendor and one API-driven vendor are implemented, to keep
  the project scoped and finishable.
