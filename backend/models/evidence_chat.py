from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from backend.core.database import Base


class EvidenceChatSession(Base):
    __tablename__ = "evidence_chat_sessions"

    id         = Column(Integer, primary_key=True, index=True)
    org_id     = Column(Integer, ForeignKey("organisations.id"), nullable=False, index=True)
    user_id    = Column(Integer, ForeignKey("users.id"), nullable=False)
    control_id = Column(String(30), nullable=True)   # None = chat across all evidence
    framework  = Column(String(20), nullable=True)
    title      = Column(String(255), nullable=True)  # auto-set from first message
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class EvidenceChatMessage(Base):
    __tablename__ = "evidence_chat_messages"

    id         = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("evidence_chat_sessions.id"), nullable=False, index=True)
    role       = Column(String(10), nullable=False)   # "user" | "assistant"
    content    = Column(Text, nullable=False)
    sources    = Column(Text, nullable=True)          # JSON list of evidence filenames used
    created_at = Column(DateTime(timezone=True), server_default=func.now())
