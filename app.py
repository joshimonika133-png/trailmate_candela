from datetime import datetime, timezone
from pathlib import Path
import sqlite3, json

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from ml_model import RiskModel
from risk_engine import build_assessment, risk_level

BASE = Path(__file__).resolve().parent
DB_PATH = BASE / "himalayan_safe.db"

app = FastAPI(
    title="HIMALAYAN SAFE API",
    description="Research/demo prototype. Not an operational warning service.",
    version="0.1.0",
)
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
model = RiskModel()

class Observation(BaseModel):
    route_name: str = Field(min_length=2, max_length=100)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    altitude_m: float = Field(ge=0, le=9000)
    rainfall_mm_3h: float = Field(ge=0, le=1000)
    temperature_c: float = Field(ge=-60, le=60)
    wind_kmh: float = Field(ge=0, le=400)
    snowfall_cm_6h: float = Field(ge=0, le=300)
    river_level_change_cm: float = Field(ge=-500, le=1000)
    slope_deg: float = Field(ge=0, le=90)

def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect() as con:
        con.execute("""
        CREATE TABLE IF NOT EXISTS assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            route_name TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            risk_level TEXT NOT NULL,
            risk_score REAL NOT NULL,
            assessment_json TEXT NOT NULL
        )
        """)
        con.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            route_name TEXT NOT NULL,
            risk_level TEXT NOT NULL,
            message TEXT NOT NULL,
            acknowledged INTEGER NOT NULL DEFAULT 0
        )
        """)

init_db()

@app.get("/")
def home():
    return FileResponse(BASE / "static" / "index.html")

@app.get("/health")
def health():
    return {"status": "ok", "mode": "DEMO", "model": "RandomForestClassifier"}

@app.get("/api/routes")
def routes():
    # Example coordinates only; replace with surveyed trail geometry.
    return [
        {"name": "Everest region (demo point)", "latitude": 27.9881, "longitude": 86.9250},
        {"name": "Annapurna region (demo point)", "latitude": 28.5983, "longitude": 83.8203},
        {"name": "Langtang region (demo point)", "latitude": 28.2117, "longitude": 85.5612},
    ]

@app.post("/api/predict")
def predict(obs: Observation):
    features = obs.model_dump()
    ml_probability = model.predict_probability(features)
    assessment = build_assessment(features, ml_probability)
    assessment["mode"] = "DEMO_MODEL_NOT_VALIDATED"
    assessment["limitations"] = [
        "Model was trained on synthetic demonstration data.",
        "This score is not a real-world probability of a disaster.",
        "Do not use this result to decide whether a route is safe.",
        "Follow official forecasts, local authorities and experienced guides."
    ]

    now = datetime.now(timezone.utc).isoformat()
    with connect() as con:
        con.execute(
            """INSERT INTO assessments
            (created_at, route_name, latitude, longitude, risk_level, risk_score, assessment_json)
            VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (now, obs.route_name, obs.latitude, obs.longitude,
             assessment["risk_level"], assessment["risk_score"], json.dumps(assessment))
        )
        if assessment["risk_level"] in ("HIGH", "VERY HIGH"):
            con.execute(
                """INSERT INTO alerts (created_at, route_name, risk_level, message)
                VALUES (?, ?, ?, ?)""",
                (now, obs.route_name, assessment["risk_level"], assessment["recommended_action"])
            )
    return assessment

@app.get("/api/assessments")
def assessments(limit: int = 30):
    limit = max(1, min(limit, 100))
    with connect() as con:
        rows = con.execute(
            "SELECT * FROM assessments ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]

@app.get("/api/alerts")
def alerts():
    with connect() as con:
        rows = con.execute("SELECT * FROM alerts ORDER BY id DESC LIMIT 50").fetchall()
    return [dict(r) for r in rows]

@app.post("/api/alerts/{alert_id}/acknowledge")
def acknowledge(alert_id: int):
    with connect() as con:
        cur = con.execute("UPDATE alerts SET acknowledged=1 WHERE id=?", (alert_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Alert not found")
    return {"status": "acknowledged", "alert_id": alert_id}

@app.get("/api/model-info")
def model_info():
    return model.info()
