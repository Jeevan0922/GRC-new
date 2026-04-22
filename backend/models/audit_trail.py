from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON, Text
from sqlalchemy.sql import func
from backend.core.database import Base


class AuditTrail(Base):
    __tablename__ = "audit_trail"

    id          = Column(Integer, primary_key=True, index=True)
    org_id      = Column(Integer, ForeignKey("organisations.id"), nullable=False, index=True)
    user_id     = Column(Integer, ForeignKey("users.id"), nullable=True)
    event_type  = Column(String(50), nullable=False)   # EVIDENCE_UPLOADED | EVIDENCE_VERIFIED | AUDIT_RUN | etc.
    event_data  = Column(JSON, nullable=True)
    prev_hash   = Column(String(64), nullable=True)    # hash of previous event
    event_hash  = Column(String(64), nullable=False)   # SHA-256(prev_hash + event_data)
    created_at  = Column(DateTime(timezone=True), server_default=func.now(), index=True)
