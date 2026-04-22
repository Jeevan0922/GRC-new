from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from backend.core.config import settings
from backend.core.database import init_db, SessionLocal
from backend.models.controls import Control
from backend.models.users import User, Organisation
from backend.models.audit import AuditHistory
from backend.models.evidence import Evidence
from backend.models.policy_version import PolicyVersion
from backend.models.remediation import RemediationTask
from backend.models.schedule import AuditSchedule
from backend.models.dpo import DPOAppointment
from backend.models.evidence_chat import EvidenceChatSession, EvidenceChatMessage
from backend.models.audit_trail import AuditTrail
from backend.data.dpdp_controls import DPDP_CONTROLS
from backend.data.soc2_controls import SOC2_CONTROLS
from backend.data.gdpr_controls import GDPR_CONTROLS
from backend.api.controls import router as controls_router
from backend.api.analysis import router as analysis_router
from backend.api.reports import router as reports_router
from backend.api.upload import router as upload_router
from backend.api.auth import router as auth_router
from backend.api.audits import router as audits_router
from backend.api.questionnaire import router as questionnaire_router
from backend.api.ml import router as ml_router
from backend.api.evidence import router as evidence_router
from backend.api.crossmap import router as crossmap_router
from backend.api.org_users import router as org_users_router
from backend.api.admin import router as admin_router
from backend.api.timeline import router as timeline_router
from backend.api.diff import router as diff_router
from backend.api.policy_versions import router as policy_versions_router
from backend.api.remediation import router as remediation_router
from backend.api.schedule import router as schedule_router
from backend.api.dpo import router as dpo_router
from backend.api.evidence_chat import router as evidence_chat_router

app = FastAPI(title=settings.APP_NAME, version=settings.VERSION)

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

def seed_super_admin():
    db = SessionLocal()
    try:
        from backend.core.security import hash_password
        from backend.models.users import UserRole
        existing = db.query(User).filter(User.role == UserRole.super_admin).first()
        if not existing:
            org = Organisation(name="ACGA Platform", industry="IT_SERVICES")
            db.add(org)
            db.flush()
            admin = User(
                email="superadmin@acga.io",
                full_name="Super Admin",
                hashed_password=hash_password("SuperAdmin@123"),
                role=UserRole.super_admin,
                org_id=org.id,
            )
            db.add(admin)
            db.commit()
            print("✅ Super Admin created — email: superadmin@acga.io | password: SuperAdmin@123")
        else:
            print("✅ Super Admin already exists")
    finally:
        db.close()


def seed_controls():
    db = SessionLocal()
    try:
        if db.query(Control).count() == 0:
            for c in DPDP_CONTROLS:
                db.add(Control(**c))
            for c in SOC2_CONTROLS:
                db.add(Control(**c))
            for c in GDPR_CONTROLS:
                db.add(Control(**c))
            db.commit()
            print(f"✅ Seeded {len(DPDP_CONTROLS)} DPDP + {len(SOC2_CONTROLS)} SOC2 + {len(GDPR_CONTROLS)} GDPR controls")
        else:
            print("✅ Controls already seeded")
    finally:
        db.close()

@app.on_event("startup")
def startup():
    init_db()
    seed_super_admin()
    seed_controls()
    _build_faiss_indexes()
    _build_opensearch_indexes()
    _pretrain_classifier()


def _pretrain_classifier():
    """Pre-train ML classifier at startup so first request is instant."""
    try:
        from backend.ml.severity_classifier import _classifier
        if not _classifier._trained:
            _classifier.train()
        print("✅ ML classifier ready")
    except Exception as e:
        print(f"⚠️  ML classifier pre-train failed: {e}")


def _build_opensearch_indexes():
    from backend.services.opensearch_client import is_available, index_controls, ensure_index
    if not is_available():
        print("ℹ️  OpenSearch not available — BM25 retrieval disabled, using FAISS-only")
        return
    db = SessionLocal()
    try:
        for framework in ["DPDP", "SOC2", "GDPR"]:
            try:
                controls = db.query(Control).filter(Control.framework == framework).all()
                index_controls(controls, framework)
            except Exception as e:
                print(f"⚠️  OpenSearch indexing failed for {framework}: {e}")
    finally:
        db.close()


def _build_faiss_indexes():
    from backend.services.faiss_index import build_control_index
    db = SessionLocal()
    try:
        for framework in ["DPDP", "SOC2", "GDPR"]:
            try:
                build_control_index(db, framework)
            except Exception as e:
                print(f"⚠️  FAISS index build failed for {framework}: {e}")
    finally:
        db.close()

app.include_router(controls_router)
app.include_router(analysis_router)
app.include_router(reports_router)
app.include_router(upload_router)
app.include_router(auth_router)
app.include_router(audits_router)
app.include_router(questionnaire_router)
app.include_router(ml_router)
app.include_router(evidence_router)
app.include_router(crossmap_router)
app.include_router(org_users_router)
app.include_router(admin_router)
app.include_router(timeline_router)
app.include_router(diff_router)
app.include_router(policy_versions_router)
app.include_router(remediation_router)
app.include_router(schedule_router)
app.include_router(dpo_router)
app.include_router(evidence_chat_router)

@app.get("/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME, "version": settings.VERSION}
