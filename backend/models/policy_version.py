from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, JSON, Text
from sqlalchemy.sql import func
from backend.core.database import Base


class PolicyVersion(Base):
    __tablename__ = "policy_versions"

    id                    = Column(Integer, primary_key=True, index=True)
    org_id                = Column(Integer, ForeignKey("organisations.id"), nullable=False, index=True)
    user_id               = Column(Integer, ForeignKey("users.id"), nullable=False)
    policy_name           = Column(String(255), nullable=False)          # user-given name e.g. "Privacy Policy"
    version_number        = Column(Integer, nullable=False, default=1)   # auto-incremented per policy_name
    filename              = Column(String(255), nullable=False)          # original uploaded filename
    framework             = Column(String(20), nullable=False)
    policy_text           = Column(Text, nullable=False)                 # extracted text stored for re-use
    rag_matches           = Column(JSON, nullable=False)                 # stored RAG results — no re-analysis needed
    compliance_percentage = Column(Float, nullable=False)
    created_at            = Column(DateTime(timezone=True), server_default=func.now())
