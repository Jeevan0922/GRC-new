import json
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session

from backend.core.database import get_db
from backend.core.security import require_auditor, require_viewer
from backend.models.users import User
from backend.models.evidence import Evidence
from backend.models.evidence_chat import EvidenceChatSession, EvidenceChatMessage
from backend.services.evidence_chat import answer_question

router = APIRouter(prefix="/api/v1/evidence/chat", tags=["Evidence Chat"])


class ChatRequest(BaseModel):
    question:   str
    session_id: Optional[int] = None   # None = start new session
    control_id: Optional[str] = None   # scope to a specific control
    framework:  str = "DPDP"


def _serialize_session(s: EvidenceChatSession) -> dict:
    return {
        "session_id": s.id,
        "control_id": s.control_id,
        "framework":  s.framework,
        "title":      s.title,
        "created_at": s.created_at.isoformat() if s.created_at else None,
        "updated_at": s.updated_at.isoformat() if s.updated_at else None,
    }


def _serialize_message(m: EvidenceChatMessage) -> dict:
    return {
        "message_id": m.id,
        "role":       m.role,
        "content":    m.content,
        "sources":    json.loads(m.sources) if m.sources else [],
        "created_at": m.created_at.isoformat() if m.created_at else None,
    }


@router.post("")
def chat(
    body: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_auditor),
):
    if not body.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    # ── Resolve or create session ─────────────────────────────────────────────
    if body.session_id:
        session = db.query(EvidenceChatSession).filter(
            EvidenceChatSession.id == body.session_id,
            EvidenceChatSession.org_id == current_user.org_id,
        ).first()
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found.")
    else:
        session = EvidenceChatSession(
            org_id=current_user.org_id,
            user_id=current_user.id,
            control_id=body.control_id.upper() if body.control_id else None,
            framework=body.framework.upper(),
            title=body.question[:80],   # first question becomes the session title
        )
        db.add(session)
        db.flush()

    # ── Load conversation history ─────────────────────────────────────────────
    history_records = db.query(EvidenceChatMessage).filter(
        EvidenceChatMessage.session_id == session.id
    ).order_by(EvidenceChatMessage.id.asc()).all()
    history = [{"role": m.role, "content": m.content} for m in history_records]

    # ── Fetch relevant evidence for this org ──────────────────────────────────
    query = db.query(Evidence).filter(
        Evidence.org_id == current_user.org_id,
        Evidence.embedding.isnot(None),
    )
    if session.control_id:
        query = query.filter(Evidence.control_id == session.control_id)
    evidence_records = query.all()

    # ── Get answer from LLM ───────────────────────────────────────────────────
    result = answer_question(
        question=body.question,
        evidence_records=evidence_records,
        history=history,
        control_id=session.control_id,
        framework=session.framework,
    )

    # ── Persist user message + assistant reply ────────────────────────────────
    db.add(EvidenceChatMessage(
        session_id=session.id,
        role="user",
        content=body.question,
        sources=None,
    ))
    db.add(EvidenceChatMessage(
        session_id=session.id,
        role="assistant",
        content=result["answer"],
        sources=json.dumps(result["sources"]),
    ))
    db.commit()
    db.refresh(session)

    return {
        "session_id": session.id,
        "question":   body.question,
        "answer":     result["answer"],
        "sources":    result["sources"],
        "grounded":   result["grounded"],
    }


@router.get("/sessions")
def list_sessions(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_viewer),
):
    sessions = db.query(EvidenceChatSession).filter(
        EvidenceChatSession.org_id == current_user.org_id,
    ).order_by(EvidenceChatSession.updated_at.desc()).all()
    return [_serialize_session(s) for s in sessions]


@router.get("/sessions/{session_id}/messages")
def get_session_messages(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_viewer),
):
    session = db.query(EvidenceChatSession).filter(
        EvidenceChatSession.id == session_id,
        EvidenceChatSession.org_id == current_user.org_id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    messages = db.query(EvidenceChatMessage).filter(
        EvidenceChatMessage.session_id == session_id,
    ).order_by(EvidenceChatMessage.id.asc()).all()

    return {
        "session":  _serialize_session(session),
        "messages": [_serialize_message(m) for m in messages],
    }


@router.delete("/sessions/{session_id}", status_code=204)
def delete_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_auditor),
):
    session = db.query(EvidenceChatSession).filter(
        EvidenceChatSession.id == session_id,
        EvidenceChatSession.org_id == current_user.org_id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")
    db.query(EvidenceChatMessage).filter(
        EvidenceChatMessage.session_id == session_id
    ).delete()
    db.delete(session)
    db.commit()
