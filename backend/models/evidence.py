from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey, JSON
from sqlalchemy.sql import func
from backend.core.database import Base


class Evidence(Base):
    __tablename__ = "evidence"

    id                  = Column(Integer, primary_key=True, index=True)
    org_id              = Column(Integer, ForeignKey("organisations.id"), nullable=False, index=True)
    user_id             = Column(Integer, ForeignKey("users.id"), nullable=False)
    control_id          = Column(String(30), nullable=False, index=True)
    framework           = Column(String(20), nullable=False)
    filename            = Column(String(255), nullable=False)
    file_hash           = Column(String(64), nullable=True, index=True)  # SHA-256
    version             = Column(Integer, nullable=False, default=1)
    evidence_type       = Column(String(50), nullable=True)
    sufficiency_verdict = Column(String(20), nullable=False)
    confidence          = Column(Float, nullable=False)
    what_missing        = Column(Text, nullable=True)
    ai_reasoning        = Column(Text, nullable=True)
    recommendations     = Column(Text, nullable=True)
    mapped_controls     = Column(JSON, nullable=True)   # list of control_ids this evidence also satisfies
    embedding           = Column(JSON, nullable=True)
    created_at          = Column(DateTime(timezone=True), server_default=func.now())
