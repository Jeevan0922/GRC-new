from sqlalchemy import Column, Integer, BigInteger, String, Float, DateTime, ForeignKey, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from backend.core.database import Base


class AuditHistory(Base):
    __tablename__ = "audit_history"

    id                    = Column(Integer, primary_key=True, index=True)
    org_id                = Column(Integer, ForeignKey("organisations.id"), nullable=False, index=True)
    user_id               = Column(Integer, ForeignKey("users.id"), nullable=False)
    framework             = Column(String(20), nullable=False)
    filename              = Column(String(255), nullable=False)
    organisation_name     = Column(String(255), nullable=False)
    compliance_percentage = Column(Float, nullable=False)
    max_penalty_inr       = Column(BigInteger, nullable=False)
    status                = Column(String(20), nullable=False, default="COMPLETE")
    audit_type            = Column(String(20), nullable=False, default="DOCUMENT")
    summary_json          = Column(JSON, nullable=False)
    findings_json         = Column(JSON, nullable=False)
    created_at            = Column(DateTime(timezone=True), server_default=func.now())
