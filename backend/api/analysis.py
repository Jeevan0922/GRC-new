from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from backend.core.database import get_db
from backend.core.security import require_auditor
from backend.models.users import User
from backend.services.rule_engine import run_rule_engine, compute_summary
from dataclasses import asdict

router = APIRouter(prefix="/api/v1/analysis", tags=["Analysis"])


class AnalysisRequest(BaseModel):
    policy_text: str
    framework: str = "DPDP"
    organisation_name: str = "Unknown Organisation"


@router.post("/run")
def run_analysis(request: AnalysisRequest, db: Session = Depends(get_db), current_user: User = Depends(require_auditor)):
    findings = run_rule_engine(request.policy_text, db, request.framework)
    summary = compute_summary(findings)

    return {
        "organisation": request.organisation_name,
        "framework": request.framework,
        "summary": summary,
        "findings": [asdict(f) for f in findings],
    }
