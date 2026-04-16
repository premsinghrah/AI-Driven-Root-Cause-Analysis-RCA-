"""
AI-Driven Root Cause Analysis Engine — FastAPI Main Application.
"""
import json
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from models.database import init_db, SessionLocal, Incident
from engine.vector_store import get_vector_store
from routers import analysis, incidents, health


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Initialize database
    init_db()
    print("[Startup] Database initialized")

    # Load demo incidents into vector store and database
    _load_demo_data()

    yield  # App is running

    print("[Shutdown] Cleaning up...")


app = FastAPI(
    title="AI-Driven Root Cause Analysis Engine",
    description="Intelligent DevOps troubleshooting — logs + metrics + errors → root cause → fixes",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware 
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API routers
app.include_router(analysis.router)
app.include_router(incidents.router)
app.include_router(health.router)

# Serve frontend static files
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")


@app.get("/")
async def serve_frontend():
    """Serve the main frontend page."""
    index_path = os.path.join(FRONTEND_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Frontend not found. Place index.html in the frontend/ directory."}


# Mount static directories
if os.path.exists(os.path.join(FRONTEND_DIR, "css")):
    app.mount("/css", StaticFiles(directory=os.path.join(FRONTEND_DIR, "css")), name="css")
if os.path.exists(os.path.join(FRONTEND_DIR, "js")):
    app.mount("/js", StaticFiles(directory=os.path.join(FRONTEND_DIR, "js")), name="js")
if os.path.exists(os.path.join(FRONTEND_DIR, "assets")):
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_DIR, "assets")), name="assets")


def _load_demo_data():
    """Load demo incidents into DB and vector store."""
    data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
    demo_file = os.path.join(data_dir, "demo_incidents.json")

    if not os.path.exists(demo_file):
        print("[Startup] No demo incidents file found")
        return

    with open(demo_file, "r") as f:
        demo_incidents = json.load(f)

    db = SessionLocal()
    store = get_vector_store()

    for inc in demo_incidents:
        # Add to DB if not exists
        existing = db.query(Incident).filter(Incident.id == inc["id"]).first()
        if not existing:
            db_inc = Incident(
                id=inc["id"],
                title=inc["title"],
                description=inc["description"],
                root_cause=inc["root_cause"],
                fix_applied=inc["fix_applied"],
                severity=inc.get("severity", "SEV3"),
                tags=inc.get("tags", ""),
            )
            db.add(db_inc)

        # Add to vector store
        store.add_incident(
            incident_id=inc["id"],
            title=inc["title"],
            description=inc["description"],
            root_cause=inc["root_cause"],
            fix_applied=inc["fix_applied"],
            severity=inc.get("severity", "SEV3"),
            tags=inc.get("tags", ""),
        )

    db.commit()
    db.close()
    print(f"[Startup] Loaded {len(demo_incidents)} demo incidents")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
