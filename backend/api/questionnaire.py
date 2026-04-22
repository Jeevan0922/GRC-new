from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List
from backend.core.database import get_db
from backend.core.security import require_auditor, require_viewer
from backend.models.controls import Control
from backend.models.audit import AuditHistory
from backend.models.users import User

router = APIRouter(prefix="/api/v1/questionnaire", tags=["Questionnaire"])

ANSWER_SCORES = {"YES": 1.0, "PARTIAL": 0.5, "NO": 0.0, "NA": None}

QUESTION_MAP = {
    # DPDP questions
    "DPDP-001": "Does your organisation process personal data only for lawful purposes with valid consent or legitimate use?",
    "DPDP-002": "Does your organisation provide a clear privacy notice to users at the point of data collection?",
    "DPDP-003": "Does your organisation obtain free, specific, informed and unambiguous consent before processing personal data?",
    "DPDP-004": "Does your organisation document legitimate use basis where consent is not required?",
    "DPDP-005": "Does your organisation implement technical and organisational measures to ensure data accuracy and security?",
    "DPDP-006": "Does your organisation collect only the minimum personal data necessary for the stated purpose?",
    "DPDP-007": "Does your organisation delete or anonymise personal data once the purpose is fulfilled?",
    "DPDP-008": "Does your organisation obtain verifiable parental consent before processing personal data of children?",
    "DPDP-009": "Does your organisation provide users a mechanism to access their personal data on request?",
    "DPDP-010": "Does your organisation allow users to correct or erase their personal data on request?",
    "DPDP-011": "Does your organisation have a published grievance redressal mechanism with a designated officer?",
    "DPDP-012": "Does your organisation have a documented process to notify the Data Protection Board and affected users of a data breach?",
    "DPDP-013": "Does your organisation ensure personal data is transferred outside India only to MeitY-approved countries?",
    "DPDP-014": "Does your organisation have Data Processing Agreements with all third-party processors?",
    "DPDP-015": "Has your organisation appointed a Data Protection Officer and conducted Data Protection Impact Assessments?",
    # SOC 2 questions
    "SOC2-CC1-1": "Does your organisation have a published Code of Conduct and ethics training programme?",
    "SOC2-CC1-2": "Does your board of directors exercise independent oversight of internal controls?",
    "SOC2-CC1-3": "Does your organisation have a documented organisational structure with clear security responsibilities?",
    "SOC2-CC2-1": "Does your organisation maintain information quality standards and internal security reporting mechanisms?",
    "SOC2-CC2-2": "Does your organisation communicate security and privacy commitments to external parties and customers?",
    "SOC2-CC3-1": "Does your organisation conduct a formal annual risk assessment and maintain a risk register?",
    "SOC2-CC3-2": "Does your organisation assess fraud risks and implement segregation of duties?",
    "SOC2-CC4-1": "Does your organisation perform ongoing monitoring and evaluation of security controls?",
    "SOC2-CC4-2": "Does your organisation track and remediate control deficiencies in a timely manner?",
    "SOC2-CC5-1": "Does your organisation have documented security policies and procedures mapped to identified risks?",
    "SOC2-CC5-2": "Does your organisation implement technology general controls including hardening and configuration management?",
    "SOC2-CC5-3": "Does your organisation enforce policy compliance and require annual staff acknowledgement?",
    "SOC2-CC6-1": "Does your organisation implement role-based access control and multi-factor authentication?",
    "SOC2-CC6-2": "Does your organisation have a formal user provisioning and deprovisioning process?",
    "SOC2-CC6-3": "Does your organisation enforce least privilege and conduct regular access reviews?",
    "SOC2-CC6-4": "Does your organisation restrict physical access to facilities with badge control and visitor logs?",
    "SOC2-CC6-5": "Does your organisation disable all system access within 24 hours of employee termination?",
    "SOC2-CC6-6": "Does your organisation encrypt all data in transit (TLS) and at rest (AES-256)?",
    "SOC2-CC7-1": "Does your organisation conduct regular vulnerability scans and penetration testing?",
    "SOC2-CC7-2": "Does your organisation have an incident response plan with SIEM monitoring?",
    "SOC2-CC7-3": "Does your organisation perform automated backups and test disaster recovery procedures?",
    "SOC2-CC7-4": "Does your organisation have documented procedures for notifying customers and regulators of incidents?",
    "SOC2-CC8-1": "Does your organisation have a formal change management process with approvals and testing?",
    "SOC2-CC8-2": "Does your organisation assess and manage security risks from vendors and third parties?",
    "SOC2-CC9-1": "Does your organisation have a tested Business Continuity Plan and risk treatment plans?",
    # GDPR questions
    "GDPR-ART5":  "Does your organisation process personal data in accordance with all six GDPR principles (lawful, fair, transparent, purpose limited, minimal, accurate, time-limited, secure)?",
    "GDPR-ART6":  "Does your organisation document a specific lawful basis for every personal data processing activity?",
    "GDPR-ART7":  "Does your organisation obtain freely given, specific, informed and unambiguous consent with easy withdrawal mechanism?",
    "GDPR-ART8":  "Does your organisation verify age and obtain parental consent before processing personal data of children under 16?",
    "GDPR-ART13": "Does your organisation provide all mandatory Article 13 information in your privacy notice at point of data collection?",
    "GDPR-ART15": "Does your organisation have a process to respond to Subject Access Requests within one month?",
    "GDPR-ART16": "Does your organisation allow data subjects to correct inaccurate personal data upon request?",
    "GDPR-ART17": "Does your organisation erase personal data upon valid erasure request and propagate to all processors?",
    "GDPR-ART20": "Does your organisation provide personal data in a structured, machine-readable format upon portability request?",
    "GDPR-ART21": "Does your organisation provide a mechanism for data subjects to object to processing for direct marketing?",
    "GDPR-ART25": "Does your organisation conduct Privacy by Design reviews for all new products and default to most privacy-protective settings?",
    "GDPR-ART28": "Does your organisation have GDPR-compliant Data Processing Agreements with all processors and sub-processors?",
    "GDPR-ART30": "Does your organisation maintain a complete and up-to-date Record of Processing Activities (RoPA)?",
    "GDPR-ART32": "Does your organisation implement encryption, pseudonymisation and other appropriate security measures for personal data?",
    "GDPR-ART33": "Does your organisation have a documented procedure to notify the supervisory authority within 72 hours of a data breach?",
    "GDPR-ART34": "Does your organisation have a procedure to notify affected individuals without undue delay for high-risk breaches?",
    "GDPR-ART35": "Does your organisation conduct Data Protection Impact Assessments (DPIAs) before high-risk processing activities?",
    "GDPR-ART37": "Has your organisation assessed whether a Data Protection Officer (DPO) is required and appointed one if so?",
    "GDPR-ART44": "Does your organisation ensure all international data transfers comply with GDPR Chapter V requirements (SCCs, adequacy decisions)?",
    "GDPR-ART77": "Does your organisation inform data subjects of their right to lodge a complaint with the supervisory authority?",
}


@router.get("/controls")
def get_questionnaire_controls(framework: str = "DPDP", db: Session = Depends(get_db), current_user: User = Depends(require_viewer)):
    controls = db.query(Control).filter(Control.framework == framework.upper()).order_by(Control.id).all()
    grouped: dict = {}
    for c in controls:
        cat = c.category or "General"
        if cat not in grouped:
            grouped[cat] = []
        grouped[cat].append({
            "control_id":   c.control_id,
            "title":        c.title,
            "section":      c.section,
            "question":     QUESTION_MAP.get(c.control_id, c.description),
            "severity_band": c.severity_band,
            "risk_weight":  c.risk_weight,
            "category":     cat,
            "sdf_only":     c.sdf_only,
        })
    return {"categories": grouped, "total": len(controls)}


class AnswerItem(BaseModel):
    control_id: str
    answer: str  # YES | PARTIAL | NO | NA


class QuestionnaireSubmit(BaseModel):
    organisation_name: str
    framework: str = "DPDP"
    answers: List[AnswerItem]


@router.post("/submit")
def submit_questionnaire(request: QuestionnaireSubmit, db: Session = Depends(get_db),
                         current_user: User = Depends(require_auditor)):
    controls = {c.control_id: c for c in db.query(Control).filter(Control.framework == request.framework).all()}

    findings = []
    total_weight = 0.0
    weighted_score = 0.0
    compliant = partial = non_compliant = 0
    max_penalty = 0

    for ans in request.answers:
        control = controls.get(ans.control_id)
        if not control:
            continue

        answer = ans.answer.upper()
        score_val = ANSWER_SCORES.get(answer)

        if score_val is None:  # N/A — exclude from scoring
            status = "NOT_APPLICABLE"
            score = -1.0
        elif score_val >= 1.0:
            status = "COMPLIANT"
            score = 1.0
            compliant += 1
            weighted_score += control.risk_weight * 1.0
            total_weight += control.risk_weight
        elif score_val >= 0.5:
            status = "PARTIAL"
            score = 0.5
            partial += 1
            weighted_score += control.risk_weight * 0.5
            total_weight += control.risk_weight
            max_penalty += control.penalty_max_inr or 0
        else:
            status = "NON_COMPLIANT"
            score = 0.0
            non_compliant += 1
            total_weight += control.risk_weight
            max_penalty += control.penalty_max_inr or 0

        findings.append({
            "control_id":       control.control_id,
            "framework":        control.framework,
            "title":            control.title,
            "section":          control.section,
            "category":         control.category,
            "severity_band":    control.severity_band,
            "risk_weight":      control.risk_weight,
            "status":           status,
            "score":            score,
            "answer":           answer,
            "remediation":      control.remediation or [],
            "evidence_types":   control.evidence_types or [],
            "legal_consequence": control.legal_consequence or "",
            "penalty_max_inr":  control.penalty_max_inr or 0,
            "similarity_score": score if score >= 0 else 0,
            "matched_keywords": [],
            "missing_keywords": [],
        })

    overall = round((weighted_score / total_weight) * 100, 1) if total_weight > 0 else 0.0
    total_scored = compliant + partial + non_compliant
    critical_gaps = [f["control_id"] for f in findings if f["status"] == "NON_COMPLIANT" and f["severity_band"] == "CRITICAL"]

    summary = {
        "total_controls":          len(request.answers),
        "compliant":               compliant,
        "partial":                 partial,
        "non_compliant":           non_compliant,
        "overall_score":           round(overall / 100, 3),
        "compliance_percentage":   overall,
        "critical_gaps":           critical_gaps,
        "max_penalty_exposure_inr": max_penalty,
    }

    findings.sort(key=lambda f: (f["status"] == "NON_COMPLIANT", f["risk_weight"]), reverse=True)

    audit = AuditHistory(
        org_id=current_user.org_id,
        user_id=current_user.id,
        framework=request.framework,
        filename="questionnaire",
        organisation_name=request.organisation_name,
        compliance_percentage=overall,
        max_penalty_inr=max_penalty,
        status="COMPLETE",
        audit_type="QUESTIONNAIRE",
        summary_json=summary,
        findings_json=findings,
    )
    db.add(audit)
    db.commit()
    db.refresh(audit)

    return {
        "audit_id":    audit.id,
        "organisation": request.organisation_name,
        "framework":   request.framework,
        "summary":     summary,
        "matches":     findings,
    }
