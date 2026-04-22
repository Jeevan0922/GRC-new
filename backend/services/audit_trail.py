import hashlib
import json
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from backend.models.audit_trail import AuditTrail


def _compute_hash(prev_hash: str, event_data: dict) -> str:
    content = (prev_hash or "") + json.dumps(event_data, sort_keys=True, default=str)
    return hashlib.sha256(content.encode()).hexdigest()


def log_event(db: Session, org_id: int, event_type: str, event_data: dict, user_id: int = None) -> AuditTrail:
    """Append an immutable event to the audit trail with hash chain."""
    # Get last event hash for this org
    last = db.query(AuditTrail).filter(
        AuditTrail.org_id == org_id
    ).order_by(AuditTrail.id.desc()).first()

    prev_hash  = last.event_hash if last else None
    event_hash = _compute_hash(prev_hash, {**event_data, "event_type": event_type, "org_id": org_id})

    entry = AuditTrail(
        org_id=org_id,
        user_id=user_id,
        event_type=event_type,
        event_data=event_data,
        prev_hash=prev_hash,
        event_hash=event_hash,
    )
    db.add(entry)
    db.flush()
    return entry


def verify_chain_integrity(db: Session, org_id: int) -> dict:
    """Verify the hash chain is unbroken — detects tampering."""
    events = db.query(AuditTrail).filter(
        AuditTrail.org_id == org_id
    ).order_by(AuditTrail.id.asc()).all()

    if not events:
        return {"intact": True, "total_events": 0, "broken_at": None}

    for i, event in enumerate(events):
        expected_hash = _compute_hash(
            event.prev_hash,
            {**event.event_data, "event_type": event.event_type, "org_id": org_id}
        )
        if expected_hash != event.event_hash:
            return {
                "intact": False,
                "total_events": len(events),
                "broken_at": event.id,
                "message": f"Hash mismatch at event #{event.id}"
            }

    return {"intact": True, "total_events": len(events), "broken_at": None}


def get_trail(db: Session, org_id: int, limit: int = 50) -> list:
    events = db.query(AuditTrail).filter(
        AuditTrail.org_id == org_id
    ).order_by(AuditTrail.id.desc()).limit(limit).all()

    return [{
        "id":         e.id,
        "event_type": e.event_type,
        "event_data": e.event_data,
        "event_hash": e.event_hash,
        "user_id":    e.user_id,
        "created_at": e.created_at.isoformat() if e.created_at else None,
    } for e in events]
