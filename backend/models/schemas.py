"""
Pydantic models for request/response schemas.
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


# ── Request Models ──────────────────────────────────────────────

class AnalysisRequest(BaseModel):
    """Input for RCA analysis."""
    logs: str = Field(default="", description="Application/system logs")
    metrics: str = Field(default="", description="Metrics data (CPU, memory, latency, etc.)")
    errors: str = Field(default="", description="Error messages or stack traces")
    system_context: str = Field(default="", description="Architecture, services, dependencies")
    include_past_incidents: bool = Field(default=True, description="Search past incidents for matches")


class IncidentCreate(BaseModel):
    """Create a new past incident record."""
    title: str
    description: str
    root_cause: str
    fix_applied: str
    severity: str = "SEV3"
    tags: str = ""


# ── Response Models ─────────────────────────────────────────────

class Hypothesis(BaseModel):
    cause: str
    evidence: list[str]
    confidence: int = Field(ge=0, le=100)


class RecommendedFixes(BaseModel):
    immediate: list[str]
    long_term: list[str]
    preventive: list[str]


class SimilarIncident(BaseModel):
    title: str
    similarity_score: float
    root_cause: str
    fix_applied: str


class RCAResult(BaseModel):
    """Full RCA analysis result."""
    id: str = ""
    timestamp: str = ""
    system_summary: str
    severity: str = "SEV3"
    key_anomalies: list[str]
    hypotheses: list[Hypothesis]
    final_root_cause: str
    causal_chain: list[str]
    recommended_fixes: RecommendedFixes
    similar_incidents: list[SimilarIncident] = []
    validation_steps: list[str]
    analysis_stages: list[dict] = []


class IncidentResponse(BaseModel):
    id: str
    title: str
    description: str
    root_cause: str
    fix_applied: str
    severity: str
    tags: str
    created_at: str


class DemoScenario(BaseModel):
    id: str
    title: str
    description: str
    logs: str
    metrics: str
    errors: str
    system_context: str
