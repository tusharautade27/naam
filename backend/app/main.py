import logging
import os
from typing import Any

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse, Response
from pydantic import BaseModel, Field, field_validator
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.agents.adjudicator.adjudicator import adjudicate_pair
from app.agents.adversary.red_team import evaluate_single_name_attacks
from app.agents.auditor.risk_control import evaluate_risk_control
from app.agents.linguist.linguist import parse_name
from app.evaluation.comprehensive import load_or_compute_comprehensive_evaluation
from app.evaluation.evaluator import evaluate_all
from app.evaluation.report import render_markdown_report
from app.matching.explanation_engine import explain_from_match
from app.matching.multilingual_matcher import match_names_multilingual
from app.matching.name_matcher import match_names
from app.screening.watchlist import (
    get_review_status,
    list_review_statuses,
    load_watchlist_data,
    screen_against_watchlist,
    set_review_status,
)
from app.security.csv_handler import (
    DEFAULT_MAX_CSV_BYTES,
    export_results_to_csv,
    parse_and_validate_csv,
)

logger = logging.getLogger("naam")

API_VERSION = "1.0.0"

app = FastAPI(
    title="NAAM API",
    description=(
        "Multilingual cross-script name matching with explainable evidence, "
        "six-script transliteration, FAISS retrieval, Linguist/Adjudicator/Adversary/"
        "Risk/Fairness agents for human review. NAAM never decides whether two "
        "records belong to the same person."
    ),
    version=API_VERSION,
)

DEFAULT_CORS_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"
cors_origins = [
    origin.strip()
    for origin in os.getenv("NAAM_CORS_ORIGINS", DEFAULT_CORS_ORIGINS).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


def _validate_non_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("Name must not be empty or whitespace only.")
    return value


class ScreeningRequest(BaseModel):
    original_name: str = Field(min_length=1, max_length=200)
    candidate_name: str = Field(min_length=1, max_length=200)

    @field_validator("original_name", "candidate_name")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        return _validate_non_blank(value)


class InvestigateRequest(BaseModel):
    original_name: str = Field(min_length=1, max_length=200)
    candidate_name: str = Field(min_length=1, max_length=200)
    original_dob: str | None = Field(default=None, max_length=40)
    candidate_dob: str | None = Field(default=None, max_length=40)
    original_location: str | None = Field(default=None, max_length=120)
    candidate_location: str | None = Field(default=None, max_length=120)
    original_aliases: list[str] = Field(default_factory=list, max_length=20)
    candidate_aliases: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("original_name", "candidate_name")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        return _validate_non_blank(value)


class SingleNameRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)

    @field_validator("name")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        return _validate_non_blank(value)


class WatchlistScreenRequest(BaseModel):
    query_name: str = Field(min_length=1, max_length=200)
    dob: str | None = Field(default=None, max_length=40)
    location: str | None = Field(default=None, max_length=120)
    top_k: int = Field(default=10, ge=1, le=25)

    @field_validator("query_name")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        return _validate_non_blank(value)


class ReviewStatusRequest(BaseModel):
    case_key: str = Field(min_length=1, max_length=250)
    status: str = Field(min_length=1, max_length=50)
    reviewer_note: str = Field(default="", max_length=500)


class CsvExportRequest(BaseModel):
    rows: list[dict[str, Any]] = Field(default_factory=list, max_length=2000)


# --- Consistent error responses -------------------------------------------


def _error(status: int, code: str, detail: str, **extra) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={"detail": detail, "error_code": code, **extra},
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    errors = [
        {
            "field": ".".join(str(part) for part in error["loc"][1:]),
            "message": error["msg"].removeprefix("Value error, "),
        }
        for error in exc.errors()
    ]
    summary = "; ".join(
        f"{e['field']}: {e['message']}" if e["field"] else e["message"]
        for e in errors
    )
    return _error(422, "validation_error", summary or "Invalid request.", errors=errors)


_HTTP_ERROR_CODES = {404: "not_found", 405: "method_not_allowed", 422: "invalid_input"}


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request, exc: StarletteHTTPException):
    code = _HTTP_ERROR_CODES.get(exc.status_code, "http_error")
    return _error(exc.status_code, code, str(exc.detail))


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error while processing %s", request.url.path)
    return _error(500, "internal_error", "An unexpected error occurred.")


def _run_match(request: ScreeningRequest) -> dict:
    try:
        return match_names(request.original_name, request.candidate_name)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


# --- Core & Legacy-Compatible Endpoints -----------------------------------


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "NAAM API", "version": API_VERSION}


@app.post("/api/v1/screen")
def screen_names(request: ScreeningRequest):
    """Match result: score, verdict, scripts, transliteration evidence."""
    return _run_match(request)


@app.post("/api/v1/explain")
def explain_names(request: ScreeningRequest):
    """Explainable evidence (name parts, differences, review guidance)."""
    return explain_from_match(_run_match(request))


@app.post("/api/v1/analyze")
def analyze_names(request: ScreeningRequest):
    """Screening result and explanation from a single matching pass."""
    match = _run_match(request)
    return {"screening": match, "explanation": explain_from_match(match)}


@app.get("/api/v1/evaluation")
def evaluation_report(
    include_results: bool = Query(
        False, description="Include every per-pair result."
    ),
):
    """Evaluation on synthetic datasets (assumed labels, not ground truth)."""
    reports = evaluate_all()
    if not include_results:
        for report in reports.values():
            report.pop("results")
    return reports


@app.get("/api/v1/evaluation/report", response_class=PlainTextResponse)
def evaluation_markdown_report():
    """The evaluation report rendered as Markdown."""
    return render_markdown_report()


# --- Mentor-Extended Six-Script, Agent, Watchlist, Bulk & Audit Endpoints -


@app.post("/api/v1/investigate")
def investigate_pair(request: InvestigateRequest):
    """Six-script screening + Linguist structural parse + Adjudicator investigation."""
    try:
        result = adjudicate_pair(
            original_name=request.original_name,
            candidate_name=request.candidate_name,
            original_dob=request.original_dob,
            candidate_dob=request.candidate_dob,
            original_location=request.original_location,
            candidate_location=request.candidate_location,
            original_aliases=request.original_aliases,
            candidate_aliases=request.candidate_aliases,
        )
        case_key = f"{request.original_name}::{request.candidate_name}"
        result["review_status"] = get_review_status(case_key)["status"]
        return result
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.post("/api/v1/linguist/parse")
def linguist_parse(request: SingleNameRequest):
    """Parse a single name across all six scripts with cultural hypotheses."""
    try:
        return parse_name(request.name)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.get("/api/v1/watchlist/sample")
def get_watchlist_sample():
    """Return the documented local UN/OFAC sample watchlist entries."""
    return load_watchlist_data()


@app.post("/api/v1/screen/watchlist")
def screen_watchlist(request: WatchlistScreenRequest):
    """Retrieve Top-K candidates from UN/OFAC sample watchlist and adjudicate."""
    try:
        return screen_against_watchlist(
            query_name=request.query_name,
            dob=request.dob,
            location=request.location,
            top_k=request.top_k,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.post("/api/v1/screen/bulk")
async def bulk_screen_csv(file: UploadFile = File(...)):
    """Upload a validated CSV for batch pair or UN/OFAC watchlist screening."""
    raw = bytearray()

    try:
        while chunk := await file.read(64 * 1024):
            raw.extend(chunk)

            if len(raw) > DEFAULT_MAX_CSV_BYTES:
                raise HTTPException(
                    status_code=413,
                    detail=(
                        "CSV file exceeds maximum allowed size "
                        f"({DEFAULT_MAX_CSV_BYTES} bytes)."
                    ),
                )

        parsed = parse_and_validate_csv(bytes(raw), filename=file.filename)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    finally:
        await file.close()

    results: list[dict[str, Any]] = []
    for row in parsed["valid_rows"]:
        orig = row["original_name"]
        cand = row["candidate_name"]
        try:
            if cand:
                adj = adjudicate_pair(
                    original_name=orig,
                    candidate_name=cand,
                    original_dob=row["dob"],
                    original_location=row["location"],
                )
                scr = adj["screening"]
                case_key = f"bulk::{row['row']}::{orig}::{cand}"
                results.append({
                    "row": row["row"],
                    "case_key": case_key,
                    "original_name": orig,
                    "candidate_name": cand,
                    "original_script": scr["detected_scripts"]["original"],
                    "candidate_script": scr["detected_scripts"]["candidate"],
                    "similarity_score": scr["similarity_score"],
                    "verdict": scr["verdict"],
                    "adjudicator_verdict": adj["verdict"],
                    "human_review_status": get_review_status(case_key)["status"],
                    "explanation": adj["explanation"],
                    "matched_source": "Pair Input",
                })
            else:
                wl = screen_against_watchlist(
                    query_name=orig,
                    dob=row["dob"],
                    location=row["location"],
                    top_k=1,
                )
                top = wl["candidates"][0] if wl["candidates"] else None
                case_key = f"bulk::{row['row']}::{orig}::{top['record_id'] if top else 'NONE'}"
                results.append({
                    "row": row["row"],
                    "case_key": case_key,
                    "original_name": orig,
                    "candidate_name": top["primary_name"] if top else "",
                    "original_script": top["adjudication"]["screening"]["detected_scripts"]["original"] if top else "",
                    "candidate_script": top["script"] if top else "",
                    "similarity_score": top["similarity_score"] if top else 0,
                    "verdict": top["adjudication"]["screening"]["verdict"] if top else "no_match",
                    "adjudicator_verdict": top["verdict"] if top else "review_likely_non_match",
                    "human_review_status": get_review_status(case_key)["status"],
                    "explanation": top["adjudication"]["explanation"] if top else "No candidate returned.",
                    "matched_source": f"{top['list_source']} ({top['record_id']})" if top else "Watchlist",
                })
        except ValueError as err:
            parsed["validation_errors"].append({"row": row["row"], "error": str(err)})

    return {
        "mode": parsed["mode"],
        "total_valid_rows": len(results),
        "validation_errors": parsed["validation_errors"],
        "results": results,
    }


@app.post("/api/v1/screen/bulk/export")
def export_bulk_csv(request: CsvExportRequest):
    """Export bulk screening rows as formula-injection-safe CSV."""
    csv_text = export_results_to_csv(request.rows)
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=naam_screening_results.csv"},
    )


@app.post("/api/v1/review/status")
def update_review_status(request: ReviewStatusRequest):
    """Update human-review triage status for a screening case."""
    try:
        return set_review_status(
            case_key=request.case_key,
            status=request.status,
            reviewer_note=request.reviewer_note,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.get("/api/v1/review/status")
def get_all_review_statuses():
    """List recorded human-review statuses in the current session."""
    return {"items": list_review_statuses()}


@app.post("/api/v1/adversary/run")
def run_adversary_on_name(request: SingleNameRequest):
    """Generate and test all 12 adversarial attacks on a single input name."""
    try:
        return evaluate_single_name_attacks(request.name)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.get("/api/v1/evaluation/comprehensive")
def comprehensive_evaluation(
    alpha: float = Query(default=0.15, ge=0.02, le=0.5),
):
    """Comprehensive evaluation report: Name Atlas, Baselines, Retriever, Red Team, Risk & Fairness."""
    report = load_or_compute_comprehensive_evaluation()
    if abs(alpha - 0.15) > 1e-6:
        report = dict(report)
        report["risk_control"] = evaluate_risk_control(target_risk_alpha=alpha, delta=0.05)
    return report
