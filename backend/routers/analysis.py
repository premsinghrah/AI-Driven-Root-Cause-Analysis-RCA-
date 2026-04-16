"""
Analysis Router — Main RCA analysis endpoint.
"""
import json
from fastapi import APIRouter, HTTPException
from models.schemas import AnalysisRequest, RCAResult
from engine.rca_engine import run_analysis
from models.database import SessionLocal, AnalysisRecord

router = APIRouter(prefix="/api", tags=["analysis"])


@router.post("/analyze", response_model=None)
async def analyze(request: AnalysisRequest):
    """
    Perform Root Cause Analysis on provided logs, metrics, and errors.
    """
    # Validate at least some input is provided
    if not any([request.logs.strip(), request.metrics.strip(), request.errors.strip()]):
        raise HTTPException(
            status_code=400,
            detail="At least one of logs, metrics, or errors must be provided"
        )

    try:
        result = await run_analysis(
            logs=request.logs,
            metrics=request.metrics,
            errors=request.errors,
            system_context=request.system_context,
            include_past_incidents=request.include_past_incidents,
        )

        # Save to database
        try:
            db = SessionLocal()
            record = AnalysisRecord(
                id=result.get("id", ""),
                input_logs=request.logs[:5000],
                input_metrics=request.metrics[:2000],
                input_errors=request.errors[:2000],
                input_context=request.system_context[:2000],
                result_json=json.dumps(result),
                severity=result.get("severity", "SEV3"),
                root_cause=result.get("final_root_cause", "")[:500],
            )
            db.add(record)
            db.commit()
            db.close()
        except Exception as e:
            print(f"[DB] Failed to save analysis: {e}")

        return result

    except Exception as e:
        print(f"[Analysis] Error: {e}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.get("/analysis/{analysis_id}")
async def get_analysis(analysis_id: str):
    """Retrieve a past analysis by ID."""
    db = SessionLocal()
    record = db.query(AnalysisRecord).filter(AnalysisRecord.id == analysis_id).first()
    db.close()
    if not record:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return json.loads(record.result_json)


@router.get("/analyses")
async def list_analyses():
    """List recent analyses."""
    db = SessionLocal()
    records = db.query(AnalysisRecord).order_by(AnalysisRecord.created_at.desc()).limit(20).all()
    db.close()
    return [
        {
            "id": r.id,
            "severity": r.severity,
            "root_cause": r.root_cause,
            "created_at": r.created_at.isoformat() if r.created_at else "",
        }
        for r in records
    ]
