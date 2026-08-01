import logging
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db, init_db
from app.models import AuditLog, ActionStatus
from app.schemas import UserProvisionRequest, UserProvisionResponse
from app.adapters.api_adapter import ApiVendorAdapter
from app.adapters.playwright_adapter import PlaywrightVendorAdapter

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("vendorsync")

app = FastAPI(title="VendorSync", description="SCIM-style provisioning bridge")

# Adapter registry: vendor name -> adapter instance.
# Adding a new vendor is just adding one line here, as long as it implements BaseAdapter.
ADAPTER_REGISTRY = {
    "api_vendor": ApiVendorAdapter(),
    "browser_vendor": PlaywrightVendorAdapter(),
}


@app.on_event("startup")
async def on_startup():
    await init_db()


async def _log_action(db: AsyncSession, vendor: str, action: str, user_id: str, status: ActionStatus, detail: str):
    entry = AuditLog(vendor=vendor, action=action, target_user_id=user_id, status=status, details=detail)
    db.add(entry)
    await db.commit()


@app.post("/provision/{vendor}/users", response_model=UserProvisionResponse)
async def provision_user(vendor: str, req: UserProvisionRequest, db: AsyncSession = Depends(get_db)):
    adapter = ADAPTER_REGISTRY.get(vendor)
    if adapter is None:
        raise HTTPException(status_code=404, detail=f"Unknown vendor '{vendor}'")

    try:
        result = await adapter.provision_user(req.user_id, req.email, req.full_name)
        status = ActionStatus.SUCCESS if result["status"] == "success" else ActionStatus.SKIPPED_DUPLICATE
        await _log_action(db, vendor, "create_user", req.user_id, status, result["detail"])
        return UserProvisionResponse(vendor=vendor, user_id=req.user_id, status=result["status"], detail=result["detail"])

    except Exception as e:
        logger.exception("Provisioning failed for vendor=%s user=%s", vendor, req.user_id)
        await _log_action(db, vendor, "create_user", req.user_id, ActionStatus.FAILURE, str(e))
        raise HTTPException(status_code=502, detail=f"Provisioning failed: {e}")


@app.get("/health")
async def health():
    return {"status": "ok"}
