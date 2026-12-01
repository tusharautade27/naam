# NAAM — Multilingual Cross-Script Name Matching and Screening

NAAM compares names across six writing systems, retrieves candidate records via
FAISS, explains phonetic/transliteration/structural evidence, stress-tests
evasion attacks, and audits statistical risk and group fairness for **human
review**. NAAM never decides whether two records belong to the same person or
automatically clears/confirms sanctions matches.

## Supported scripts and capabilities

| Capability | Status |
|---|---|
| Six-script detection & matching (`Latin`, `Devanagari`, `Tamil`, `Arabic`, `Cyrillic`, `Han`) | Supported (`app/matching/six_script.py`, `multilingual_matcher.py`) |
| Legacy Latin ↔ Devanagari API (`/api/v1/screen`, `/explain`, `/analyze`) | Preserved for backward compatibility |
| Cross-Script Retriever (`CrossScriptEncoder` + FAISS `IndexFlatIP`) | Trained on CPU using 512-dimensional diagonal metric scaling and cosine-margin loss (`models/checkpoints/naam_retriever.npz`) |
| Linguist Agent (`app/agents/linguist/`) | Script/token detection, initials, Han family-first, Arabic/Slavic/mononym parsing |
| Adjudicator Agent (`app/agents/adjudicator/`) | Evidence-grounded investigation, DOB/location/alias checks, counterfactuals |
| Adversary Red Team (`app/agents/adversary/`) | 12 attack categories, before/after ASR, retraining with programmatically generated synthetic adversarial examples |
| Statistical Risk Control & Fairness Auditors (`app/agents/auditor/`) | Clopper-Pearson/Hoeffding bounds on synthetic calibration split; origin-group FPR audit |
| Watchlist & Bulk CSV Workbench | Local UN/OFAC sample watchlist (`data/raw/sanctions_sample.json`), CSV upload & formula-safe export |

## Limitations and governance

- **Synthetic benchmarks**: Name Atlas (1,605 pairs) and legacy evaluation sets use `synthetic_assumed` labels, **not** verified real-world identity ground truth.
- **No automated identity decisions**: `human_approval_required` is always `True`.
- **Offline watchlist fallback**: Watchlist screening uses a documented local sample dataset modeled on UN Consolidated & OFAC SDN schemas rather than live external feeds.
- **Fairness metadata**: `origin_group` metadata is strictly audit-only and is never used as a matching feature.

## Install and run (macOS / Linux)

Requirements: Python 3.11+ (tested on Python 3.14.3 arm64), Node.js 20+.

```bash
# 1. Backend (http://localhost:8000, Swagger docs at /docs)
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# 2. Frontend (http://localhost:5173) — in a second terminal
cd frontend
npm install
npm run dev
```

## Reproducible pipelines, tests, and checks

```bash
# Build Name Atlas dataset & train Cross-Script Retriever + run full evaluation
cd backend
.venv/bin/python scripts/build_name_atlas.py
.venv/bin/python scripts/train_retriever.py
.venv/bin/python scripts/run_full_evaluation.py

# Backend tests (141 tests)
.venv/bin/python -m pytest -v

# Frontend lint & production build
cd ../frontend
npm run lint && npm run build
```

## Documentation index

- [docs/architecture.md](docs/architecture.md) — Modular system architecture and data flow
- [docs/API.md](docs/API.md) — Complete REST API reference
- [docs/DATASET.md](docs/DATASET.md) — Name Atlas six-script dataset, splits, and leakage prevention
- [docs/MODEL_TRAINING.md](docs/MODEL_TRAINING.md) — Contrastive retriever architecture and training
- [docs/EVALUATION_REPORT.md](docs/EVALUATION_REPORT.md) — 7-method baseline comparison, retrieval, latency
- [docs/ADVERSARIAL_REPORT.md](docs/ADVERSARIAL_REPORT.md) — 12-category Red-Team ASR & retraining
- [docs/RISK_CERTIFICATE.md](docs/RISK_CERTIFICATE.md) — Preliminary Conformal Risk Control & UCB analysis
- [docs/FAIRNESS_REPORT.md](docs/FAIRNESS_REPORT.md) — Origin-group FPR/FNR audit & limitations
- [docs/USER_GUIDE.md](docs/USER_GUIDE.md) — Analyst workflow & CSV format guide
- [docs/FINAL_PROJECT_REPORT.md](docs/FINAL_PROJECT_REPORT.md) — Capstone summary report
- [docs/IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md) — Verification log & requirement status
