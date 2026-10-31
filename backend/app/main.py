from app.matching.explanation_engine import explain_name_match
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.matching.name_matcher import match_names

app = FastAPI(
    title="NAAM API",
    description="Multilingual name matching and identity screening",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class ScreeningRequest(BaseModel):
    original_name: str = Field(min_length=1, max_length=200)
    candidate_name: str = Field(min_length=1, max_length=200)


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "NAAM API"}


@app.post("/api/v1/screen")
def screen_names(request: ScreeningRequest):
    try:
        return match_names(
            request.original_name,
            request.candidate_name,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
@app.post("/api/v1/explain")
def explain_names(request: ScreeningRequest):
    try:
        return explain_name_match(
            request.original_name,
            request.candidate_name,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    