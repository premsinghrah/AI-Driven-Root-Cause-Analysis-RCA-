# 🧠 AI-Driven Root Cause Analysis (RCA) Engine

> An intelligent DevOps troubleshooting system that analyzes logs, metrics, and errors to identify root causes and suggest fixes — like a Senior SRE Engineer.

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🧠 Multi-Hypothesis Reasoning | Generates 3-5 hypotheses with evidence and confidence scores |
| 📊 Confidence Scoring | 0-100% confidence per hypothesis with visual gauges |
| 🔗 Causal Chain Visualization | Step-by-step failure propagation diagram |
| 🔍 Past Incident Matching | Similarity search against incident database |
| 🎯 Severity Classification | Automatic SEV1/SEV2/SEV3 classification |
| 💊 Remediation Suggestions | Immediate + Long-term + Preventive fixes |
| 🔮 Simulation Thinking | Forward-looking impact analysis |
| 🤖 AI-Powered (Optional) | Google Gemini LLM for deep reasoning |
| 📋 Demo Scenarios | 3 pre-built scenarios for instant testing |

## 🚀 Quick Start

### 1. Install Dependencies
```bash
cd backend
pip3 install -r requirements.txt
```

### 2. Start the Server
```bash
cd backend
python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Open the Dashboard
Navigate to **http://localhost:8000** in your browser.

### 4. Try a Demo
Click any **Quick Demo** button → Click **🚀 Analyze Root Cause** → View results!

## 🤖 Enable AI Mode (Optional)

For enhanced LLM-powered analysis using Google Gemini:

```bash
export GEMINI_API_KEY="your-api-key-here"
cd backend
python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Get a free API key at [aistudio.google.com](https://aistudio.google.com)

> The system works perfectly without an API key using the built-in rule-based engine.

## 📁 Project Structure

```
├── backend/
│   ├── main.py                 # FastAPI app
│   ├── config.py               # Configuration
│   ├── engine/
│   │   ├── rca_engine.py       # Core 8-stage analysis pipeline
│   │   ├── log_parser.py       # Log parsing & pattern detection
│   │   ├── metrics_analyzer.py # Metrics anomaly detection
│   │   ├── llm_client.py       # Gemini AI integration
│   │   ├── vector_store.py     # Past incident similarity search
│   │   └── severity_classifier.py
│   ├── models/
│   │   ├── schemas.py          # Request/response models
│   │   └── database.py         # SQLite database
│   ├── routers/
│   │   ├── analysis.py         # /api/analyze endpoint
│   │   ├── incidents.py        # /api/incidents CRUD
│   │   └── health.py           # /api/health
│   └── data/
│       ├── demo_incidents.json # 5 past incidents
│       └── demo_scenarios.json # 3 test scenarios
├── frontend/
│   ├── index.html              # Dashboard SPA
│   ├── css/styles.css          # Dark-mode design system
│   └── js/
│       ├── app.js              # Main application logic
│       └── api.js              # API client
└── README.md
```

## 🔧 Tech Stack

- **Backend:** Python 3.9+ · FastAPI · SQLAlchemy · SQLite
- **Frontend:** HTML5 · Vanilla CSS · JavaScript
- **AI:** Google Gemini API (optional) · Rule-based fallback engine
- **Similarity:** Text-based matching (ChromaDB optional)

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/analyze` | Run RCA analysis |
| GET | `/api/demo-scenarios` | Get demo test cases |
| GET | `/api/incidents` | List past incidents |
| POST | `/api/incidents` | Create new incident |
| GET | `/api/health` | Health check |

## 🎓 Final Year Project

Built as a final year project demonstrating AI-driven DevOps troubleshooting with:
- Multi-stage reasoning pipeline (8 stages)
- Pattern matching for 15+ failure types
- Hypothesis-driven root cause identification
- Evidence-based confidence scoring
- Past incident memory and similarity matching
