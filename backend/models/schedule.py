from sqlalchemy import Column, Integer, String, Boolean, Date, DateTime, ForeignKey
from sqlalchemy.sql import func
from backend.core.database import Base


class AuditSchedule(Base):
    __tablename__ = "audit_schedules"

    id               = Column(Integer, primary_key=True, index=True)
    org_id           = Column(Integer, ForeignKey("organisations.id"), nullable=False, index=True)
    created_by       = Column(Integer, ForeignKey("users.id"), nullable=False)
    framework        = Column(String(20), nullable=False)
    label            = Column(String(255), nullable=False)          # e.g. "Quarterly DPDP Review"
    frequency_days   = Column(Integer, nullable=False, default=90)  # 30 | 90 | 180 | 365
    next_run         = Column(Date, nullable=False)
    last_run         = Column(Date, nullable=True)
    is_active        = Column(Boolean, default=True)
    notify_email     = Column(String(255), nullable=True)           # optional reminder email
    created_at       = Column(DateTime(timezone=True), server_default=func.now())
    updated_at       = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
