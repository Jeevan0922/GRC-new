from sqlalchemy import Column, Integer, String, Date, DateTime, ForeignKey, Boolean, Text
from sqlalchemy.sql import func
from backend.core.database import Base


class DPOAppointment(Base):
    __tablename__ = "dpo_appointments"

    id                  = Column(Integer, primary_key=True, index=True)
    org_id              = Column(Integer, ForeignKey("organisations.id"), nullable=False, unique=True, index=True)
    created_by          = Column(Integer, ForeignKey("users.id"), nullable=False)

    # DPO details
    full_name           = Column(String(255), nullable=False)
    email               = Column(String(255), nullable=False)
    phone               = Column(String(50),  nullable=True)
    is_external         = Column(Boolean, default=False)       # True = third-party DPO
    organisation_name   = Column(String(255), nullable=True)   # if external

    # Appointment dates
    appointed_on        = Column(Date, nullable=False)
    term_end_date       = Column(Date, nullable=True)          # None = indefinite
    renewal_reminder_days = Column(Integer, default=30)        # alert N days before term end

    # Regulatory references
    framework           = Column(String(20), default="DPDP")   # DPDP | GDPR
    legal_basis         = Column(Text, nullable=True)          # e.g. "Section 10, DPDP Act 2023"
    notes               = Column(Text, nullable=True)

    is_active           = Column(Boolean, default=True)
    created_at          = Column(DateTime(timezone=True), server_default=func.now())
    updated_at          = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
