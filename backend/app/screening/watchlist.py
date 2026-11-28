"""Watchlist screening against documented UN/OFAC sample data."""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.agents.adjudicator.adjudicator import adjudicate_pair
from app.agents.retriever.encoder import CrossScriptEncoder
from app.agents.retriever.index import VectorRetrieverIndex

REPO_ROOT = Path(__file__).resolve().parents[3]
SANCTIONS_SAMPLE_PATH = REPO_ROOT / "data" / "raw" / "sanctions_sample.json"

VALID_REVIEW_STATUSES = {
    "pending_review",
    "escalated",
    "cleared_by_reviewer",
    "confirmed_review",
}

_REVIEW_LOCK = threading.Lock()
_REVIEW_LEDGER: dict[str, dict[str, Any]] = {}


def load_watchlist_data() -> dict[str, Any]:
    """Load the documented local UN/OFAC sample watchlist."""
    with SANCTIONS_SAMPLE_PATH.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def screen_against_watchlist(
    query_name: str,
    dob: str | None = None,
    location: str | None = None,
    top_k: int = 10,
) -> dict[str, Any]:
    """Retrieve Top-K watchlist candidates via FAISS and adjudicate each."""
    data = load_watchlist_data()
    entries = data["entries"]

    # Index primary names AND aliases while deduplicating back to record_id
    indexed_rows: list[dict[str, Any]] = []
    entry_by_id: dict[str, dict[str, Any]] = {}
    for ent in entries:
        entry_by_id[ent["record_id"]] = ent
        indexed_rows.append({
            "record_id": ent["record_id"],
            "name": ent["primary_name"],
            "matched_on": "primary_name",
        })
        for alias in ent.get("aliases", []):
            indexed_rows.append({
                "record_id": ent["record_id"],
                "name": alias,
                "matched_on": "alias",
            })

    encoder = CrossScriptEncoder.load()
    index = VectorRetrieverIndex(indexed_rows, encoder=encoder)
    raw_hits, latency_ms = index.search(query_name, top_k=min(len(indexed_rows), top_k * 3))

    # Deduplicate by record_id keeping the highest retrieval score
    best_by_record: dict[str, dict[str, Any]] = {}
    for hit in raw_hits:
        rid = hit["record_id"]
        if rid not in best_by_record:
            best_by_record[rid] = hit
        if len(best_by_record) >= top_k:
            break

    candidates: list[dict[str, Any]] = []
    for rank, (rid, hit) in enumerate(best_by_record.items(), start=1):
        ent = entry_by_id[rid]
        adj = adjudicate_pair(
            original_name=query_name,
            candidate_name=ent["primary_name"],
            original_dob=dob,
            candidate_dob=ent.get("dob"),
            original_location=location,
            candidate_location=ent.get("country"),
            candidate_aliases=ent.get("aliases", []),
            encoder=encoder,
        )
        candidates.append({
            "rank": rank,
            "record_id": rid,
            "list_source": ent["list_source"],
            "program": ent["program"],
            "primary_name": ent["primary_name"],
            "script": ent["script"],
            "aliases": ent.get("aliases", []),
            "dob": ent.get("dob"),
            "country": ent.get("country"),
            "matched_surface": hit["name"],
            "matched_on": hit["matched_on"],
            "retrieval_score": hit["retrieval_score"],
            "similarity_score": adj["screening"]["similarity_score"],
            "verdict": adj["verdict"],
            "confidence": adj["confidence"],
            "human_approval_required": True,
            "review_status": get_review_status(f"{query_name}::{rid}")["status"],
            "adjudication": adj,
        })

    # Re-rank by combined retrieval + structural similarity for clean reviewer triage
    candidates.sort(
        key=lambda c: (c["similarity_score"], c["retrieval_score"]),
        reverse=True,
    )
    for idx, c in enumerate(candidates, start=1):
        c["rank"] = idx

    return {
        "query_name": query_name,
        "query_dob": dob,
        "query_location": location,
        "watchlist_metadata": data["metadata"],
        "index_backend": index.backend,
        "model_status": encoder.metadata.get("model_status", "unknown"),
        "retrieval_latency_ms": round(latency_ms, 3),
        "total_watchlist_records": len(entries),
        "candidates": candidates[:top_k],
    }


def set_review_status(case_key: str, status: str, reviewer_note: str = "") -> dict[str, Any]:
    """Record a human reviewer's triage status in the session ledger."""
    if status not in VALID_REVIEW_STATUSES:
        raise ValueError(
            f"Invalid review status '{status}'. Allowed: {sorted(VALID_REVIEW_STATUSES)}"
        )
    record = {
        "case_key": case_key,
        "status": status,
        "reviewer_note": reviewer_note.strip()[:500],
        "updated_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    with _REVIEW_LOCK:
        _REVIEW_LEDGER[case_key] = record
    return record


def get_review_status(case_key: str) -> dict[str, Any]:
    with _REVIEW_LOCK:
        return _REVIEW_LEDGER.get(
            case_key,
            {"case_key": case_key, "status": "pending_review", "reviewer_note": "", "updated_at_utc": None},
        )


def list_review_statuses() -> list[dict[str, Any]]:
    with _REVIEW_LOCK:
        return list(_REVIEW_LEDGER.values())
