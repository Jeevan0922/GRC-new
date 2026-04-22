from sqlalchemy import Column, Integer, BigInteger, String, Float, Boolean, Text, DateTime, JSON
from sqlalchemy.sql import func
from backend.core.database import Base

class Control(Base):
    __tablename__ = "controls"

    id                = Column(Integer, primary_key=True, index=True)
    control_id        = Column(String(30), unique=True, nullable=False, index=True)
    framework         = Column(String(20), nullable=False, index=True)
    phase             = Column(String(5), nullable=True)
    section           = Column(String(255), nullable=False)
    title             = Column(String(255), nullable=False)
    description       = Column(Text, nullable=False)
    category          = Column(String(100), nullable=True)
    nlp_keywords      = Column(JSON, nullable=False, default=list)
    severity_band     = Column(String(10), nullable=False, index=True)
    risk_weight       = Column(Float, nullable=False, default=0.5)
    legal_consequence = Column(Text, nullable=True)
    penalty_max_inr   = Column(BigInteger, nullable=True)
    cross_maps        = Column(JSON, nullable=True, default=dict)
    remediation       = Column(JSON, nullable=True, default=list)
    evidence_types    = Column(JSON, nullable=True, default=list)
    sdf_only          = Column(Boolean, default=False)
    created_at        = Column(DateTime(timezone=True), server_default=func.now())
    updated_at        = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
