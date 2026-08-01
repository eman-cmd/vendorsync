from pydantic import BaseModel, EmailStr
from typing import Optional
import datetime


class UserProvisionRequest(BaseModel):
    user_id: str
    email: EmailStr
    full_name: str


class UserProvisionResponse(BaseModel):
    vendor: str
    user_id: str
    status: str
    detail: Optional[str] = None


class AuditLogOut(BaseModel):
    id: str
    vendor: str
    action: str
    target_user_id: str
    status: str
    details: Optional[str] = None
    created_at: datetime.datetime

    class Config:
        from_attributes = True
