"""
SQLAlchemy 2.x models. AuditLog stores every provisioning action attempt,
success or failure -- mirrors "store operational logs and audit records"
from the job description.
"""
import datetime
import enum
import uuid

from sqlalchemy import String, DateTime, Enum, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ActionStatus(str, enum.Enum):
    SUCCESS = "success"
    FAILURE = "failure"
    SKIPPED_DUPLICATE = "skipped_duplicate"


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    vendor: Mapped[str] = mapped_column(String, nullable=False)
    action: Mapped[str] = mapped_column(String, nullable=False)  # create_user, update_user, delete_user, get_user
    target_user_id: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[ActionStatus] = mapped_column(Enum(ActionStatus), nullable=False)
    details: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.datetime.now(datetime.timezone.utc)
    )

    def __repr__(self) -> str:
        return f"<AuditLog {self.vendor}/{self.action}/{self.target_user_id} -> {self.status}>"
