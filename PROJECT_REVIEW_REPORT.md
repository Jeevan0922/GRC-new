# ACGA v4.0 — Project Review Report
**Automated Compliance Governance & Audit Platform**
**Prepared for Mentor Review**

---

## 1. Project Overview

**Project Name:** ACGA (Automated Compliance Governance & Audit) v4.0
**Version:** 4.0.0
**Type:** Full-Stack AI-Powered GRC (Governance, Risk & Compliance) Platform
**Purpose:** Automates compliance auditing of organizational policy documents against regulatory frameworks using NLP, ML, and LLM-based reasoning.

---

## 2. Technology Stack

| Layer | Technology |
|---|---|
| Backend Framework | FastAPI (Python) |
| Frontend Framework | React + TypeScript (Vite) |
| Database | PostgreSQL 16 |
| Search Engine | OpenSearch 2.13 (BM25 full-text search) |
| Vector Search | FAISS (Facebook AI Similarity Search) |
| ML Models | XGBoost, LightGBM, CatBoost, RandomForest (Stacking Ensemble) |
| LLM | Ollama (LLaMA 3.2 — local inference) |
| Embeddings | Sentence Transformers (all-MiniLM / cross-encoder) |
| ML Tracking | MLflow |
| Containerization | Docker + Docker Compose |
| Cloud Infrastructure | AWS (Terraform IaC) |
| Auth | JWT (access + refresh tokens, HTTP-only cookies) |

---

## 3. Regulatory Frameworks Supported

| Framework | Description |
|---|---|
| DPDP Act 2023 | India's Digital Personal Data Protection Act |
| SOC 2 Type II | Service Organization Control (US) |
| GDPR (EU 2016/679) | General Data Protection Regulation (Europe) |

---

## 4. System Architecture

```
User Browser
    │
    ▼
React Frontend (TypeScript + Vite)
    │  REST API calls
    ▼
FastAPI Backend (Python)
    ├── RAG Pipeline (PDF → Chunks → FAISS + OpenSearch → Controls)
    ├── ML Severity Classifier (Stacking Ensemble)
    ├── LLM Reasoning (Ollama / LLaMA 3.2)
    ├── Rule Engine (keyword-based scoring)
    └── Hybrid Scorer (Rule + NLP + ML combined)
    │
    ├── PostgreSQL (structured data)
    ├── FAISS Index (vector embeddings)
    └── OpenSearch (BM25 keyword search)
```

**Cloud Deployment (AWS via Terraform):**
- ECS Fargate (backend containers)
- RDS PostgreSQL (managed database)
- AWS OpenSearch Service
- S3 + CloudFront (frontend hosting)
- ALB (Application Load Balancer)
- VPC with public/private subnets

---

## 5. Features Completed ✅

### 5.1 Authentication & User Management
- JWT-based login/register with access + refresh tokens stored in HTTP-only cookies
- Role-based access control: `super_admin`, `org_admin`, `auditor`, `viewer`
- Organisation-scoped data isolation
- Rate limiting on auth endpoints (slowapi)
- Super admin auto-seeding on startup
- User management UI (Users page)
- Admin panel for super admin

### 5.2 Compliance Analysis Engine (Core Feature)
- PDF and TXT policy document upload and text extraction (pdfminer)
- Text chunking using LangChain RecursiveCharacterTextSplitter
- Hybrid retrieval: BM25 (OpenSearch) + FAISS vector search with Reciprocal Rank Fusion (RRF)
- Control matching against DPDP, SOC2, GDPR control databases
- Status classification: COMPLIANT / PARTIAL / NON_COMPLIANT
- Compliance percentage and penalty exposure calculation
- Critical gap identification

### 5.3 ML Severity Classifier
- 5-class severity prediction: COMPLIANT, LOW, MEDIUM, HIGH, CRITICAL
- Stacking ensemble: XGBoost + LightGBM + CatBoost + RandomForest → Logistic Regression meta-learner
- SMOTE oversampling for class balance
- 13 engineered features (risk weight, NLP confidence, evidence count, days since audit, etc.)
- SHAP explainability — top 3 factors shown per prediction
- DiCE counterfactual generation — "what-if" scenarios to improve compliance
- MLflow experiment tracking and model logging
- Synthetic training data generation (2000 samples, 400 per class)
- Real feedback blending (3x weight) when auditor corrections accumulate

### 5.4 Active Learning Loop
- Uncertainty sampling via Shannon entropy
- High-entropy predictions flagged for auditor review
- Auto-retrain trigger when 20+ auditor overrides accumulate
- Active learning status dashboard (progress to retrain, total retrains)

### 5.5 Data Drift Detection
- PSI (Population Stability Index) per feature
- Evidently AI integration (with PSI fallback)
- Drift log stored as JSONL
- Alert when PSI > 0.20 on any feature
- Drift history endpoint

### 5.6 LLM Reasoning (AI Explanations)
- Optional LLaMA 3.2 via Ollama for per-control plain-language explanations
- AI executive summary generation
- Priority action recommendations
- Evidence chat: RAG-based Q&A over uploaded evidence documents

### 5.7 Evidence Management
- Evidence file upload per control (linked to org + control_id)
- Evidence embedding stored for semantic search
- Evidence assessor service (automated sufficiency scoring)
- Evidence chat sessions with conversation history (multi-turn Q&A)

### 5.8 Report Generation
- PDF compliance report (ReportLab) — professional layout with:
  - Executive summary table
  - Penalty exposure
  - Per-control findings with remediation steps
  - DiCE counterfactual tables
- DOCX compliance report (python-docx)
- Statement of Applicability (SOA) DOCX document
- Download from dashboard

### 5.9 Audit History & Timeline
- All audits saved to database with full findings JSON
- Audit history page with filtering
- Timeline view (chronological audit events per org)
- Policy version diff (compare two audit versions side-by-side)

### 5.10 Remediation Tracker
- Create remediation tasks from audit findings (bulk or manual)
- Task fields: control_id, severity, priority, status, due_date, assigned_to
- Status workflow: OPEN → IN_PROGRESS → RESOLVED / WONT_FIX
- Overdue detection
- Stats endpoint (open, in_progress, overdue, critical_open)
- Dashboard strip showing live remediation stats

### 5.11 Cross-Framework Mapper
- Maps controls across DPDP ↔ SOC2 ↔ GDPR
- Full matrix view
- Org-scoped (only shows frameworks the org has audited)
- Per-control mapping detail

### 5.12 Questionnaire Module
- Structured compliance questionnaire
- Answer scoring feeds into ML severity prediction

### 5.13 Audit Schedule
- Schedule recurring audits (daily/weekly/monthly/quarterly/annual)
- Overdue and due-soon alerts shown on dashboard
- Schedule management UI

### 5.14 DPO (Data Protection Officer) Tracker
- Appoint DPO with term dates
- Renewal reminder alerts (configurable days before expiry)
- Compliance gap detection (no DPO = gap flag)
- DPO history for audit trail
- Required under DPDP Act 2023 and GDPR Article 37

### 5.15 Risk Heatmap
- Visual risk heatmap page (severity × likelihood matrix)

### 5.16 Audit Trail
- Immutable audit trail for all sensitive actions
- Stored in `audit_trail` table

### 5.17 Infrastructure as Code (Terraform)
- Full AWS deployment configuration:
  - VPC, subnets, NAT gateway, internet gateway
  - Security groups (ALB, backend, RDS, OpenSearch)
  - RDS PostgreSQL (encrypted, deletion protection, 7-day backup)
  - AWS OpenSearch Service (encrypted at rest + in transit)
  - ECS Fargate cluster + task definition + service
  - ALB with health checks
  - S3 + CloudFront for frontend (OAC, HTTPS redirect, SPA fallback)
  - CloudWatch log group (30-day retention)
  - IAM roles for ECS task execution

### 5.18 Frontend Pages (12 pages)
| Page | Purpose |
|---|---|
| Login | Authentication |
| Dashboard | Main analysis + results + charts |
| History | Past audit records |
| Questionnaire | Compliance questionnaire |
| CrossMap | Cross-framework control mapping |
| Users | User management |
| AdminPanel | Super admin controls |
| Timeline | Audit event timeline |
| Diff | Policy version comparison |
| Remediation | Remediation task tracker |
| RiskHeatmap | Risk visualization |
| Schedule | Audit schedule management |

---

## 6. Database Models (11 tables)

| Model | Purpose |
|---|---|
| Organisation | Multi-tenant org management |
| User | Users with roles |
| Control | Compliance controls (DPDP/SOC2/GDPR) |
| AuditHistory | Audit results with full findings JSON |
| Evidence | Uploaded evidence files with embeddings |
| EvidenceChatSession | Multi-turn chat sessions over evidence |
| EvidenceChatMessage | Individual chat messages |
| PolicyVersion | Policy document versions |
| RemediationTask | Remediation action items |
| AuditSchedule | Recurring audit schedules |
| DPOAppointment | DPO appointment records |
| AuditTrail | Immutable action log |

---

## 7. API Endpoints Summary (20 routers)

| Router | Prefix | Key Endpoints |
|---|---|---|
| auth | /auth | register, login, logout, refresh, /me |
| controls | /api/v1/controls | list, get by framework |
| analysis | /api/v1/analysis | run analysis |
| upload | /api/v1/upload | policy upload, LLM analyse |
| reports | /api/v1/reports | PDF/DOCX/SOA download |
| audits | /api/v1/audits | list, get, delete |
| questionnaire | /api/v1/questionnaire | submit answers |
| ml | /api/v1/ml | predict, feedback, retrain, drift, active learning |
| evidence | /api/v1/evidence | upload, list, delete |
| evidence_chat | /api/v1/evidence/chat | chat, sessions, messages |
| crossmap | /api/v1/crossmap | matrix, per-control mapping |
| org_users | /api/v1/org | list org users |
| admin | /api/v1/admin | super admin operations |
| timeline | /api/v1/timeline | audit timeline |
| diff | /api/v1/diff | policy version diff |
| policy_versions | /api/v1/policy-versions | version management |
| remediation | /api/v1/remediation | CRUD tasks, bulk-create, stats |
| schedule | /api/v1/schedules | CRUD schedules, alerts |
| dpo | /api/v1/dpo | appoint, update, status, history |

---

## 8. ML Pipeline Details

### Training Data
- 2000 synthetic samples (400 per class, perfectly balanced)
- Real auditor feedback blended at 3x weight when available
- SMOTE applied on training set for further balance

### Model Architecture
```
Input Features (13) → SMOTE → Train/Test Split (80/20)
    ↓
Stacking Ensemble (StratifiedKFold cv=5):
    ├── XGBoost (n=500, depth=6, lr=0.05)   — weight 30%
    ├── LightGBM (n=500, leaves=64)          — weight 30%
    ├── CatBoost (iter=500, depth=8)         — weight 25%
    └── RandomForest (n=300, depth=12)       — weight 15%
    ↓
Meta-Learner: Logistic Regression
    ↓
Output: 5-class severity + SHAP factors + DiCE counterfactuals
```

### Features Used
1. section_encoded
2. framework_encoded
3. risk_weight
4. industry_type
5. company_size
6. answer_score
7. org_flag_sdf (Significant Data Fiduciary flag)
8. org_flag_cross_border
9. nlp_confidence
10. negation_detected
11. evidence_count
12. days_since_last_audit
13. previous_severity

---

## 9. What is Pending / Not Yet Done ❌

### 9.1 Testing
- No unit tests written for backend services
- No integration tests for API endpoints
- No frontend component tests
- `test_ml.py` exists at root but needs expansion
- No CI/CD pipeline configured (GitHub Actions / CodePipeline)

### 9.2 Security Hardening
- CORS is set to `allow_origins=["*"]` — needs to be restricted to specific domains in production
- `secure=False` on cookies — needs to be `True` in production (HTTPS)
- No HTTPS/TLS configured in Docker Compose (only in Terraform)
- Secret key is hardcoded as default in config — must be rotated before production

### 9.3 DPO Page (Frontend)
- DPO API is fully built in backend but there is no dedicated DPO frontend page in the React app
- DPO data is not surfaced in the UI

### 9.4 MLflow UI
- MLflow tracking is configured and logging runs, but no MLflow UI server is exposed in Docker Compose for easy access

### 9.5 Alembic Migrations
- Database uses `init_db()` (SQLAlchemy `create_all`) instead of proper Alembic migration scripts
- No migration history — schema changes require manual intervention in production

### 9.6 Ollama / LLM Setup
- LLaMA 3.2 via Ollama is used for AI reasoning but Ollama is not included in Docker Compose
- Users must manually install and run Ollama separately
- No fallback message shown in UI when Ollama is not running

### 9.7 Email / Notification System
- Audit schedule alerts and DPO renewal reminders are only shown in the UI
- No email notifications implemented (no SMTP integration)

### 9.8 Multi-Language Support
- Platform is English-only
- No i18n/l10n support

### 9.9 Terraform Remote State
- S3 backend for Terraform state is commented out — needs to be enabled before team/production use

### 9.10 Frontend — Missing Pages
- No dedicated DPO management page
- No dedicated Evidence Chat page (chat is embedded inside evidence upload component)
- No ML model performance dashboard (MLflow metrics not surfaced in UI)

### 9.11 Rate Limiting — Incomplete Coverage
- Rate limiting is applied on auth endpoints only
- Upload and analysis endpoints are not rate-limited (risk of abuse)

### 9.12 Audit Trail — Not Fully Wired
- AuditTrail model and service exist but not all sensitive actions (e.g., user deletion, role changes) are consistently logged

---

## 10. Project Statistics

| Metric | Count |
|---|---|
| Backend Python files | ~45 files |
| Frontend TypeScript/TSX files | ~20 files |
| Database tables | 12 |
| API routers | 20 |
| Regulatory controls seeded | DPDP + SOC2 + GDPR (3 frameworks) |
| ML features | 13 |
| ML model classes | 5 (COMPLIANT, LOW, MEDIUM, HIGH, CRITICAL) |
| Frontend pages | 12 |
| Terraform resources | ~25 AWS resources |
| Docker services | 4 (postgres, opensearch, backend, frontend) |

---

## 11. How to Run the Project

### Local (Docker Compose)
```bash
# 1. Copy environment file
cp .env.example .env

# 2. Start all services
docker-compose up --build

# 3. Access
# Frontend: http://localhost
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs

# Default super admin credentials:
# Email: superadmin@acga.io
# Password: SuperAdmin@123
```

### AWS Deployment (Terraform)
```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
# Fill in: db_password, secret_key, backend_image
terraform init
terraform plan
terraform apply
```

---

## 12. Key Innovations / Differentiators

1. **Hybrid Retrieval** — Combines BM25 (OpenSearch) + FAISS vector search using Reciprocal Rank Fusion for better control matching than either alone.

2. **Stacking Ensemble ML** — 4 gradient boosting models stacked with Logistic Regression meta-learner, trained with SMOTE and 5-fold cross-validation.

3. **SHAP Explainability** — Every ML prediction comes with top-3 SHAP factors explaining why a control was flagged at a given severity.

4. **DiCE Counterfactuals** — "What-if" scenarios showing the minimum changes needed to improve a control's severity rating (actionable remediation guidance).

5. **Active Learning Loop** — System learns from auditor corrections and auto-retrains when enough feedback accumulates, improving over time.

6. **Data Drift Detection** — PSI-based monitoring detects when live prediction data diverges from training distribution, triggering alerts.

7. **Multi-Framework Cross-Mapping** — Single audit can be mapped across DPDP, SOC2, and GDPR simultaneously.

8. **Evidence RAG Chat** — Auditors can ask natural language questions about uploaded evidence documents using LLM + vector search.

---

*Report generated from codebase analysis — ACGA v4.0*
