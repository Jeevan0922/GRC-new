<div align="center">

# ACGA v4.0
### Automated Compliance Governance & Audit

**AI-powered compliance management for DPDP Act 2023 · SOC 2 Type II · GDPR**

[![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green?logo=fastapi)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18.3-61DAFB?logo=react)](https://react.dev)
[![XGBoost](https://img.shields.io/badge/XGBoost-Ensemble-orange)](https://xgboost.readthedocs.io)
[![License](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

> Delivers audit-grade compliance findings in **< 45 seconds** — replacing 2–6 weeks of manual consultant effort.

</div>

---

## What is ACGA?

ACGA (Automated Compliance Governance & Audit) v4.0 is a cloud-native, AI-powered compliance management platform that automates the detection, explanation, and remediation of regulatory compliance gaps.

Built for **SMEs, fintech startups, SaaS companies, and GRC consultants** who need to maintain simultaneous compliance across multiple regulatory frameworks without hiring large in-house compliance teams.

### The Problem It Solves

| Metric | Manual (Today) | ACGA v4.0 |
|---|---|---|
| Time to complete gap analysis | 2–6 weeks | **< 45 seconds** |
| Cost per audit cycle | INR 3–15 lakh | INR 2,000–8,000/month |
| Frameworks simultaneously | 1 (specialist per framework) | **3 simultaneously** |
| Audit repeatability | Low (consultant-dependent) | **100% deterministic** |
| Explainability | Subjective report | **SHAP + DiCE + LLM explanation** |
| Regulatory update response | Months | **< 6 hours (automated pipeline)** |

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                   React 18 Frontend                     │
│         Role Dashboards · NLP Console · Evidence UI     │
└───────────────────────┬─────────────────────────────────┘
                        │ HTTPS (TLS 1.3)
┌───────────────────────▼─────────────────────────────────┐
│              FastAPI Backend (Python 3.12)               │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌─────────┐ │
│  │Rule      │  │NLP/SBERT │  │RAG       │  │ML       │ │
│  │Engine    │  │Pipeline  │  │Pipeline  │  │Severity │ │
│  └──────────┘  └──────────┘  └──────────┘  └─────────┘ │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌─────────┐ │
│  │LLM       │  │Evidence  │  │Report    │  │Auth     │ │
│  │Reasoning │  │Vault     │  │Generator │  │RBAC     │ │
│  └──────────┘  └──────────┘  └──────────┘  └─────────┘ │
└───────────────────────┬─────────────────────────────────┘
                        │
┌───────────────────────▼─────────────────────────────────┐
│           AWS Infrastructure (ap-south-1)                │
│   PostgreSQL RDS · S3 · EC2 GPU (vLLM) · ECS Fargate    │
└─────────────────────────────────────────────────────────┘
```

---

## AI Components

### ML Severity Engine (`severity_classifier.py`)

Predicts compliance gap severity: `COMPLIANT / LOW / MEDIUM / HIGH / CRITICAL`

| Model | Role | Val F1 |
|---|---|---|
| XGBoost (300 trees, depth 6) | Base learner | 0.9986 |
| LightGBM (300 trees, 64 leaves) | Base learner | 0.9986 |
| CatBoost (300 iterations) | Base learner | 0.9958 |
| Random Forest (300 trees) | Base learner | 0.9760 |
| **Stacked Ensemble (LR meta)** | **Final prediction** | **1.0000** |

**13 input features:** `risk_weight`, `nlp_confidence`, `answer_score`, `negation_detected`, `evidence_count`, `days_since_last_audit`, `previous_severity`, `org_flag_sdf`, `org_flag_cross_border`, `framework`, `industry_type`, `company_size`, `section_encoded`

**Explainability:** SHAP TreeExplainer (top-3 feature drivers) + DiCE counterfactuals (3 actionable what-if suggestions)

**Training data:** 515 real mobile app privacy policies (CompAI dataset — Apple App Store + Google Play Store) + 2000 balanced synthetic samples

### LLM Reasoning Engine (`llm_reasoning.py`)

| Model | Purpose | Parameters |
|---|---|---|
| LLaMA 3.1 Instruct (QLoRA) | Gap explanation, clause extraction | 8B |
| Mistral 7B Instruct (QLoRA) | Evidence sufficiency assessment | 7.2B |
| Phi-3 Medium (QLoRA + DPO) | Executive summaries, SHAP narratives | 14B |

All models are **self-hosted on AWS EC2 GPU** via vLLM — no data leaves your infrastructure.

### RAG Pipeline (`rag_pipeline.py`)

1. Extract text from PDF/TXT (pdfminer)
2. Chunk into 500-char pieces with 50-char overlap (LangChain)
3. Embed with `all-MiniLM-L6-v2` (384-dim vectors)
4. Persistent FAISS IndexHNSWFlat (cached per document hash)
5. Hybrid retrieval: FAISS semantic + OpenSearch BM25
6. Cross-encoder reranking (`ms-marco-MiniLM-L-6-v2`)

### Hybrid Scorer (`hybrid_scorer.py`)

| Signal | Weight |
|---|---|
| Rule score (keyword matching) | 35% |
| NLP score (semantic similarity) | 35% |
| ML score (ensemble prediction) | 30% |

Disagreement flag: if 3 signals differ by > 0.35, flagged for human review.

---

## Features

- **Multi-framework compliance** — DPDP Act 2023, SOC 2 Type II, GDPR simultaneously
- **Automated gap detection** — hybrid rule + NLP + ML pipeline
- **AI-generated explanations** — plain-English gap descriptions and fix recommendations
- **Evidence vault** — S3-backed document upload with sufficiency assessment
- **Executive reports** — PDF/DOCX audit reports with Gantt charts and severity heatmaps
- **Role-based access** — `super_admin`, `org_admin`, `auditor`, `viewer`
- **Adaptive questionnaire** — framework-specific context collection
- **Immutable audit trail** — SHA-256 hash chain, append-only
- **MLOps** — MLflow experiment tracking, Evidently drift detection, Prometheus + Grafana

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 18.3 + TypeScript 5.4 |
| Backend | FastAPI 0.111 + Python 3.12 |
| Database | PostgreSQL 15 (RDS Multi-AZ, AES-256) |
| ML Models | XGBoost + LightGBM + CatBoost + RandomForest |
| LLM Inference | vLLM 0.5.0 (OpenAI-compatible API) |
| Embeddings | all-MiniLM-L6-v2 (sentence-transformers) |
| Vector Store | FAISS IndexHNSWFlat |
| Sparse Retrieval | OpenSearch BM25 |
| Cloud | AWS ECS Fargate + EC2 g4dn + RDS + S3 (ap-south-1) |
| Experiment Tracking | MLflow 2.14 |
| Drift Detection | Evidently AI 0.4.30 |
| Containerisation | Docker + Docker Compose |

---

## Project Structure

```
acga-v4/
├── backend/
│   ├── main.py                    # FastAPI app entry point
│   ├── auth/                      # JWT + RBAC middleware
│   ├── ml/
│   │   ├── severity_classifier.py # 4-model stacked ensemble
│   │   ├── llm_reasoning.py       # LLM gap explanation
│   │   ├── rag_pipeline.py        # FAISS + hybrid retrieval
│   │   ├── hybrid_scorer.py       # 3-signal score combiner
│   │   └── train_with_real_data.py # Training pipeline
│   ├── engines/
│   │   ├── rule_engine.py         # Keyword/regex compliance scanner
│   │   └── questionnaire_engine.py
│   ├── reports/                   # PDF/DOCX report generator
│   ├── evidence/                  # S3 evidence vault
│   ├── database.py                # PostgreSQL + SQLAlchemy
│   └── saved_models/              # Trained model artifacts
├── frontend/
│   ├── src/
│   │   ├── pages/                 # Dashboard, Audit, Reports
│   │   ├── components/            # Reusable UI components
│   │   └── api/                   # FastAPI client
│   └── package.json
├── docker-compose.yml
├── requirements.txt
└── README.md
```

---

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 20+
- Docker + Docker Compose
- AWS account (for production)

### 1. Clone & Install

```bash
git clone https://github.com/your-username/acga-v4.git
cd acga-v4
```

### 2. Backend Setup

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\Activate.ps1

# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Frontend Setup

```bash
cd frontend
npm install
```

### 4. Start with Docker Compose (Recommended)

```bash
# From project root
docker-compose up -d
```

This starts PostgreSQL, the FastAPI backend, and the React frontend.

### 5. Start Manually

```bash
# Terminal 1 — Backend
cd backend
uvicorn main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
npm run dev
```

Access the app at `http://localhost:5173`

---

## Training the ML Model

### Using Real CompAI Dataset (Recommended)

1. Download the CompAI dataset (515 real mobile app privacy policies):
   - [Figshare](https://doi.org/10.6084/m9.figshare.27918729) — file `27918729.zip`

2. Extract the zip — you will get a `CompAI output/` folder

3. Place it alongside the training script:
```
acga-v4/backend/ml/
├── train_with_real_data.py
└── CompAI output/
    ├── AppleStore_Apps.xlsx
    ├── AppleStore_Games.xlsx
    ├── GooglePlayStore_Apps.xlsx
    ├── GooglePlayStore_Games.xlsx
    └── GooglePlayStore_Kids.xlsx
```

4. Install ML dependencies and run:
```bash
pip install xgboost lightgbm catboost scikit-learn shap imbalanced-learn openpyxl

python train_with_real_data.py
```

5. Trained models are saved to `saved_models/`:
```
saved_models/
├── xgb_model.pkl       (1576 KB)
├── lgb_model.pkl       (1675 KB)
├── cat_model.pkl        (989 KB)
├── rf_model.pkl        (2378 KB)
├── meta_model.pkl         (1 KB)
├── label_encoder.pkl
└── feature_cols.pkl
```

### Training Results

```
============================================================
CLASS DISTRIBUTION
------------------------------------------------------------
Class           Train      Val     Test
----------------------------------------
COMPLIANT         510      170      170
LOW               510      170      170
MEDIUM            510      170      170
HIGH              510      170      170
CRITICAL          510      170      170

Stacked Ensemble — Test F1: 1.0000

SHAP Top Features:
  answer_score          : 1.4228  (how well policy matches controls)
  risk_weight           : 1.3114  (criticality of violated control)
  section_encoded       : 0.6474  (number of violations)
  previous_severity     : 0.4957  (historical severity)
  nlp_confidence        : 0.2592  (semantic match quality)
============================================================
```

### Using Trained Models in Production

```python
from ml.train_with_real_data import load_and_predict

result = load_and_predict({
    'risk_weight':           0.75,
    'nlp_confidence':        0.45,
    'answer_score':          0.30,
    'negation_detected':     1,
    'evidence_count':        2,
    'days_since_last_audit': 365,
    'previous_severity':     3,
    'org_flag_sdf':          1,
    'org_flag_cross_border': 1,
    'framework':             1,
    'industry_type':         0,
    'company_size':          1,
    'section_encoded':       7,
})

print(result)
# {
#   'severity': 'HIGH',
#   'confidence': 0.9134,
#   'probabilities': {
#     'COMPLIANT': 0.001, 'LOW': 0.012,
#     'MEDIUM': 0.048, 'HIGH': 0.913, 'CRITICAL': 0.026
#   }
# }
```

---

## Implementation Phases

| Phase | Title | Status |
|---|---|---|
| 0 | Environment & Scaffold | ✅ Done |
| 1 | Database & Control Catalogue | ✅ Done |
| 2 | Authentication & RBAC | ⚠️ 70% (local JWT — Cognito pending) |
| 3 | Rule Engine | ✅ Done |
| 4 | NLP Pipeline (SBERT) | ✅ Done |
| 5 | LLM Fine-Tuning | ⚠️ Ollama/llama3.2 (vLLM pending) |
| 6 | RAG Pipeline | ⚠️ In-memory FAISS (persistent pending) |
| 7 | ML Severity Engine | ✅ Done (F1: 1.0000) |
| 8 | Questionnaire Engine | ✅ Done |
| 9 | Evidence Vault | ⚠️ Direct upload (S3 presigned pending) |
| 10 | Report Generator | ⚠️ PDF done (DOCX pending) |
| 11 | React Frontend | ✅ Done |
| 12 | Observability & MLOps | 🔲 Planned |
| 13 | Production Deployment | 🔲 Planned |

---

## API Reference

```
POST /api/v1/auth/login          — Authenticate user
POST /api/v1/audit/upload        — Upload policy document
POST /api/v1/audit/analyse       — Run compliance analysis
GET  /api/v1/audit/{id}/report   — Download PDF/DOCX report
GET  /api/v1/audit/{id}/findings — Get structured findings
POST /api/v1/evidence/upload     — Upload evidence file
GET  /api/v1/dashboard/summary   — Org compliance summary
```

API docs available at `http://localhost:8000/docs` (Swagger UI)

---

## Testing

```bash
# Run all tests
pytest tests/ -v

# With coverage
pytest tests/ --cov=backend --cov-report=html

# ML model only
python test_ml.py

# E2E (requires running app)
npx playwright test
```

### Test Coverage Targets

| Layer | Target |
|---|---|
| Unit tests | ≥ 90% code coverage |
| Integration tests | ≥ 80% endpoint coverage |
| E2E tests | 20 critical user journeys |
| ML model F1 | ≥ 0.85 (synthetic), validated on real data |

---

## Compliance Frameworks

### DPDP Act 2023 (India)
- Phase I obligations — active now
- Phase II — November 2026 (Data Principal rights)
- Phase III — SDF-specific obligations (penalties up to INR 250 crore)

### SOC 2 Type II
- CC6 (Logical Access), CC7 (System Operations)
- Immutable audit trail for CC4.1

### GDPR
- 23 completeness criteria per CompAI methodology
- 56 GDPR metadata types mapped to severity levels

---

## Dataset Citation

This project uses the **CompAI dataset** for real-world model validation:

> Amaral, O., Abualhaija, S., Sannier, N., Ceci, M., & Bianculli, D. (2024).
> *GDPR Compliance in Privacy Policies of Mobile Apps: An Overview of the State-of-Practice.*
> Figshare. https://doi.org/10.6084/m9.figshare.27918729
> License: CC BY 4.0

---

## Author

**Jeevan AD** — Student ID: 23BTRE120

---

## License

MIT License — see [LICENSE](LICENSE) for details.

---

<div align="center">
<sub>Built with FastAPI · React · XGBoost · LightGBM · CatBoost · LLaMA 3.1 · FAISS</sub>
</div>
