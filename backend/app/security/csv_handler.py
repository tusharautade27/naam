"""Secure CSV parsing, validation, and formula-safe export."""

from __future__ import annotations

import csv
import io
import os
from typing import Any

DEFAULT_MAX_CSV_BYTES = int(os.getenv("NAAM_MAX_CSV_BYTES", str(2 * 1024 * 1024)))
DEFAULT_MAX_CSV_ROWS = int(os.getenv("NAAM_MAX_CSV_ROWS", "1000"))

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_csv_cell(value: Any) -> str:
    """Prevent CSV/spreadsheet formula injection by prefixing risky leaders."""
    text = "" if value is None else str(value)
    if text.startswith(_FORMULA_PREFIXES):
        return "'" + text
    return text


def parse_and_validate_csv(
    raw_bytes: bytes,
    filename: str | None = None,
    max_bytes: int = DEFAULT_MAX_CSV_BYTES,
    max_rows: int = DEFAULT_MAX_CSV_ROWS,
) -> dict[str, Any]:
    """Validate uploaded CSV bytes and return normalized screening rows."""
    if filename and not filename.lower().endswith(".csv"):
        raise ValueError("Uploaded file must have a .csv extension.")
    if not raw_bytes:
        raise ValueError("Uploaded CSV file is empty.")
    if len(raw_bytes) > max_bytes:
        raise ValueError(
            f"CSV file exceeds maximum allowed size ({max_bytes} bytes)."
        )

    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("CSV file must be valid UTF-8 text.") from exc

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("CSV header row is missing.")

    headers = [h.strip() for h in reader.fieldnames if h]
    header_set = set(headers)
    if "original_name" not in header_set and "name" not in header_set:
        raise ValueError(
            "CSV must include an 'original_name' (or 'name') column, "
            "and optionally 'candidate_name', 'dob', and 'location'."
        )

    rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    for idx, raw_row in enumerate(reader, start=1):
        if idx > max_rows:
            raise ValueError(f"CSV exceeds maximum allowed row limit ({max_rows}).")

        clean = {k.strip(): (v or "").strip() for k, v in raw_row.items() if k}
        orig = clean.get("original_name") or clean.get("name") or ""
        cand = clean.get("candidate_name") or ""
        dob = clean.get("dob") or None
        location = clean.get("location") or None

        if not orig or len(orig) > 200 or not any(ch.isalnum() for ch in orig):
            errors.append({
                "row": idx,
                "error": "Invalid or missing original_name (must be 1-200 chars with letters/numbers).",
            })
            continue
        if cand and (len(cand) > 200 or not any(ch.isalnum() for ch in cand)):
            errors.append({
                "row": idx,
                "error": "Invalid candidate_name (must be 1-200 chars with letters/numbers).",
            })
            continue

        rows.append({
            "row": idx,
            "original_name": orig,
            "candidate_name": cand or None,
            "dob": dob,
            "location": location,
        })

    if not rows and not errors:
        raise ValueError("CSV contains no data rows.")

    mode = "pair_screening" if any(r["candidate_name"] for r in rows) else "watchlist_screening"
    return {
        "mode": mode,
        "headers": headers,
        "valid_rows": rows,
        "validation_errors": errors,
    }


def export_results_to_csv(rows: list[dict[str, Any]]) -> str:
    """Serialize screening results safely to CSV with formula-injection protection."""
    output = io.StringIO()
    fieldnames = [
        "row",
        "original_name",
        "candidate_name",
        "original_script",
        "candidate_script",
        "similarity_score",
        "verdict",
        "adjudicator_verdict",
        "human_review_status",
        "explanation",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for r in rows:
        writer.writerow({k: sanitize_csv_cell(r.get(k, "")) for k in fieldnames})
    return output.getvalue()
