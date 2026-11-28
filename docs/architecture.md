# NAAM System Architecture

```
frontend/ (React 19 + TypeScript + Vite)
  ├── src/api.ts, src/types.ts
  └── src/components/
        ├── NameScreeningForm.tsx     Single-pair 6-script screening + Linguist + Adjudicator
        ├── WatchlistWorkbench.tsx    UN/OFAC sample Top-10 FAISS retrieval + review status
        ├── BulkScreeningPanel.tsx    CSV upload, validation, search/filter, formula-safe export
        ├── EvaluationDashboard.tsx   7-method baselines, script-pair F1, Retriever metrics
        ├── AdversaryDashboard.tsx    Interactive 12-category Red-Team probe + ASR tables
        └── AuditDashboard.tsx        Conformal Risk Control + Fairness Auditor dashboards

backend/ (FastAPI + Python + FAISS + RapidFuzz + Indic-Transliteration)
  ├── app/main.py                     REST API, validation, CORS, error handling
  ├── app/matching/
  │     ├── name_matcher.py           Legacy-compatible Latin <-> Devanagari matcher
  │     ├── part_matching.py          Greedy token-part alignment
  │     ├── transliteration.py        ITRANS Devanagari candidate generator
  │     ├── explanation_engine.py     Deterministic evidence builder
  │     ├── six_script.py             6-script detection, confusable folding, romanization
  │     ├── multilingual_matcher.py   Full 6-script part-aligned matcher
  │     └── baselines.py              7-method comparative evaluator
  ├── app/agents/
  │     ├── linguist/linguist.py      Cultural & structural name parser
  │     ├── retriever/                Char/byte/phonetic encoder, contrastive trainer, FAISS index
  │     ├── adjudicator/adjudicator.py Evidence synthesis, metadata & counterfactual checks
  │     ├── adversary/red_team.py     12-category attack generator & retraining cycle
  │     └── auditor/                  risk_control.py (Clopper-Pearson/CRC) & fairness.py
  ├── app/datasets/name_atlas.py      Entity-disjoint 6-script dataset builder
  ├── app/screening/watchlist.py      UN/OFAC local sample screening & review ledger
  └── app/security/csv_handler.py     CSV validation & formula-injection neutralization
```

## Design principles

1. **Backward compatibility**: All PR 1–6 endpoints (`/api/v1/screen`, `/explain`, `/analyze`, `/evaluation`) and tests remain intact.
2. **CPU-first reproducibility**: Runs on macOS arm64/x86 CPU without paid external APIs or GPU dependencies.
3. **Human-in-the-loop safety**: Every screening and adjudication verdict is advisory only (`human_approval_required: true`).
4. **Fairness isolation**: `origin_group` metadata in Name Atlas is structurally decoupled from all matchers and encoders.
