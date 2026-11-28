# NAAM API Reference

Base URL: `http://localhost:8000`. Interactive OpenAPI docs: `/docs`.

All name inputs must be 1–200 characters, non-blank, and contain at least one letter or number.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness & API version check (`1.0.0`) |
| POST | `/api/v1/screen` | Legacy-compatible match result (score, verdict, alignment) |
| POST | `/api/v1/explain` | Legacy-compatible reviewer explanation (`recommendation: "manual_review"`) |
| POST | `/api/v1/analyze` | Combined `screening` + `explanation` from one matching pass |
| POST | `/api/v1/investigate` | Full 6-script match + Linguist + Adjudicator + DOB/location/alias checks |
| POST | `/api/v1/linguist/parse` | Standalone Linguist cultural/structural name parse |
| GET | `/api/v1/watchlist/sample` | Documented local UN/OFAC sample watchlist (`data/raw/sanctions_sample.json`) |
| POST | `/api/v1/screen/watchlist` | Top-K FAISS retrieval + Adjudicator investigation against sample watchlist |
| POST | `/api/v1/screen/bulk` | Secure `.csv` upload (max 2 MB, 1,000 rows) for batch pair or watchlist screening |
| POST | `/api/v1/screen/bulk/export` | Export screened rows as formula-injection-safe `.csv` |
| POST | `/api/v1/review/status` | Update human-review status (`pending_review`, `escalated`, `confirmed_review`, `cleared_by_reviewer`) |
| GET | `/api/v1/review/status` | List session human-review decisions |
| POST | `/api/v1/adversary/run` | Generate and test 12 adversarial attacks on a single name |
| GET | `/api/v1/evaluation` | Legacy 150-pair + supplementary synthetic evaluation |
| GET | `/api/v1/evaluation/report` | Legacy evaluation rendered as Markdown |
| GET | `/api/v1/evaluation/comprehensive` | Full Name Atlas, 7-baseline, Retriever, Adversary, Risk (`?alpha=0.15`), and Fairness report |

## Example: `POST /api/v1/investigate`

```json
{
  "original_name": "Zhang Wei",
  "candidate_name": "张伟",
  "original_location": "China",
  "candidate_location": "China"
}
```

Returns `verdict`, `human_approval_required: true`, `confidence`, `screening` (6-script alignment), `linguist` (both sides + `east_asian_family_first`), `metadata_checks`, `supporting_evidence`, `conflicting_evidence`, `missing_information`, `counterfactual_checks`, and `review_guidance`.

## Error format

Every error returns a JSON object with `detail` and `error_code`:
- `422` (`validation_error` / `invalid_input`)
- `404` (`not_found`) / `405` (`method_not_allowed`)
- `500` (`internal_error`)
