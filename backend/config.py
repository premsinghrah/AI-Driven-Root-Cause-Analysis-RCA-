"""
Configuration for the AI-driven RCA Engine.
"""
import os

# --- API Keys ---
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# --- Server ---
HOST = "0.0.0.0"
PORT = 8000
DEBUG = True

# --- Database ---
DATABASE_URL = "sqlite:///./data/rca_engine.db"

# --- Vector Store ---
CHROMA_PERSIST_DIR = "./data/chroma_db"

# --- LLM Settings ---
LLM_MODEL = "gemini-1.5-flash"
LLM_TEMPERATURE = 0.3
LLM_MAX_TOKENS = 4096

# --- Analysis ---
MIN_HYPOTHESES = 3
MAX_HYPOTHESES = 5
CONFIDENCE_THRESHOLD = 30  # minimum confidence to keep a hypothesis

# --- Paths ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
FRONTEND_DIR = os.path.join(os.path.dirname(BASE_DIR), "frontend")
