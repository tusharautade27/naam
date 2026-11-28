# NAAM User Guide

## 1. Starting the Application Locally (macOS)

```bash
# Terminal 1 — Backend API
cd backend
source .venv/bin/activate
uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend Workbench
cd frontend
npm run dev
```

Open `http://localhost:5173`.

## 2. Workbench Views

1. **Pair screening**:
   - Enter any two names in Latin, Devanagari, Tamil, Arabic, Cyrillic, or Han (or click an example chip).
   - Optionally expand **Add optional Adjudicator metadata** to supply DOB, location/country, and comma-separated aliases.
   - Review the similarity score, six-script detection, transliteration bridge, part-by-part alignment, **Linguist Agent** cultural parsing, **Adjudicator Agent** supporting/conflicting/missing evidence + counterfactuals, and update the **Human-review status** dropdown.
2. **UN/OFAC watchlist**:
   - Enter a subject name (plus optional DOB and country) to retrieve the **Top-10** matching candidates from the documented local sample watchlist (`data/raw/sanctions_sample.json`) via FAISS.
   - Search/filter results by text or script, click **Inspect** for full Adjudicator reasoning, and record human review triage status.
3. **Bulk CSV**:
   - Upload a `.csv` file (up to 2 MB / 1,000 rows) or click **Run 7-Row Six-Script Sample CSV** (also saved at `data/raw/sample_bulk_screening.csv`).
   - Required column: `original_name` (or `name`). Optional columns: `candidate_name`, `dob`, `location`.
   - If `candidate_name` is included, NAAM screens pairs; if omitted, NAAM screens each row against the UN/OFAC sample watchlist.
   - Search, filter by verdict, set human-review status per row, and click **Export CSV** (protected against spreadsheet formula injection).
4. **Evaluation & baselines**:
   - Inspect Name Atlas six-script statistics, 7-method baseline comparison, filterable script-pair F1 breakdown, FAISS Cross-Script Retriever Recall@1/@5/@10 & P95 latency, and legacy 150-pair + supplementary regression tables.
5. **Adversary red team**:
   - Run 12 live adversarial attacks (homoglyphs, Unicode confusables, order swaps, dropped/added parts, punctuation, whitespace, mixed scripts) on any input name and review held-out before/after ASR and Retriever retraining metrics.
6. **Risk & fairness audit**:
   - Adjust target miss-rate risk $\alpha$ (`0.05`–`0.20`) to inspect Conformal Risk Control threshold selection, 95% Clopper-Pearson UCBs, false-alert vs manual-review trade-offs, and origin-group Fairness audit tables.
