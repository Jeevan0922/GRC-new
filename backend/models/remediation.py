from sqlalchemy import Column, Integer, String, Text, Date, DateTime, ForeignKey
from sqlalchemy.sql import func
from backend.core.database import Base


class RemediationTask(Base):
    __tablename__ = "remediation_tasks"

    id           = Column(Integer, primary_key=True, index=True)
    org_id       = Column(Integer, ForeignKey("organisations.id"), nullable=False, index=True)
    created_by   = Column(Integer, ForeignKey("users.id"), nullable=False)
    assigned_to  = Column(Integer, ForeignKey("users.id"), nullable=True)   # user_id
    control_id   = Column(String(30), nullable=False, index=True)
    framework    = Column(String(20), nullable=False)
    title        = Column(String(255), nullable=False)
    severity     = Column(String(10), nullable=False)                        # CRITICAL|HIGH|MEDIUM|LOW
    status       = Column(String(20), nullable=False, default="OPEN")        # OPEN|IN_PROGRESS|RESOLVED|WONT_FIX
    priority     = Column(String(10), nullable=False, default="MEDIUM")      # HIGH|MEDIUM|LOW
    notes        = Column(Text, nullable=True)
    due_date     = Column(Date, nullable=True)
    resolved_at  = Column(DateTime(timezone=True), nullable=True)
    created_at   = Column(DateTime(timezone=True), server_default=func.now())
    updated_at   = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
