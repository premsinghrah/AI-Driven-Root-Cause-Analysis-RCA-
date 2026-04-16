"""
Incidents Router — CRUD for past incidents + demo data.
"""
import json
import os
import uuid
from fastapi import APIRouter, HTTPException
from models.schemas import IncidentCreate, IncidentResponse
from models.database import SessionLocal, Incident
from engine.vector_store import get_vector_store

router = APIRouter(prefix="/api", tags=["incidents"])


@router.get("/incidents")
async def list_incidents():
    """List all past incidents."""
    db = SessionLocal()
    incidents = db.query(Incident).order_by(Incident.created_at.desc()).all()
    db.close()
    return [
        {
            "id": i.id,
            "title": i.title,
            "description": i.description,
            "root_cause": i.root_cause,
            "fix_applied": i.fix_applied,
            "severity": i.severity,
            "tags": i.tags,
            "created_at": i.created_at.isoformat() if i.created_at else "",
        }
        for i in incidents
    ]


@router.post("/incidents")
async def create_incident(incident: IncidentCreate):
    """Create a new past incident."""
    db = SessionLocal()
    inc = Incident(
        id=str(uuid.uuid4())[:8],
        title=incident.title,
        description=incident.description,
        root_cause=incident.root_cause,
        fix_applied=incident.fix_applied,
        severity=incident.severity,
        tags=incident.tags,
    )
    db.add(inc)
    db.commit()
    db.close()

    # Also add to vector store
    store = get_vector_store()
    store.add_incident(
        incident_id=inc.id,
        title=incident.title,
        description=incident.description,
        root_cause=incident.root_cause,
        fix_applied=incident.fix_applied,
        severity=incident.severity,
        tags=incident.tags,
    )

    return {"id": inc.id, "message": "Incident created"}


@router.get("/demo-scenarios")
async def get_demo_scenarios():
    """Get demo test scenarios for the RCA engine."""
    data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")
    scenarios_file = os.path.join(data_dir, "demo_scenarios.json")
    
    if os.path.exists(scenarios_file):
        with open(scenarios_file, "r") as f:
            return json.load(f)
    return []
