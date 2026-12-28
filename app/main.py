from pathlib import Path
import os, json
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from .models import CallInput, SimulationRequest
from .engine import simulate, FIXTURES
from .storage import persist
root=Path(__file__).resolve().parents[1]
app=FastAPI(title="NexGenVoice AI",version="1.0.0",description="Mock field-service voice-agent workflow. No real calls are placed.")
SCENARIOS=json.loads((root/"data/scenarios.json").read_text(encoding="utf-8"))

def run(calls):
    try: result=simulate(calls)
    except ValueError as exc: raise HTTPException(400,detail=str(exc))
    result.update(persist(result))
    return result

@app.get("/api/health")
def health():
    return {"status":"ready","graph":"LangGraph","ai_mode":"gemini" if os.getenv("AI_MODE")=="gemini" and os.getenv("GOOGLE_API_KEY") else "offline-rule","postgres_configured":bool(os.getenv("POSTGRES_DSN")),"mongo_configured":bool(os.getenv("MONGO_URI")),"langsmith_configured":bool(os.getenv("LANGSMITH_API_KEY"))}
@app.get("/api/fixtures")
def fixtures(): return {"visits":FIXTURES["visits"],"technicians":FIXTURES["technicians"],"slots":FIXTURES["slots"],"waiting_list":FIXTURES["waiting_list"],"scenarios":SCENARIOS}
@app.post("/api/simulate")
def simulation(payload:SimulationRequest): return run(payload.calls)
@app.post("/api/evaluate")
def evaluate():
    result=run([CallInput.model_validate(s) for s in SCENARIOS])
    result["evaluation"]=[{"id":sc["id"],"name":sc["label"],"expected":sc["expected"],"actual":r["status"],"pass":sc["expected"]==r["status"]} for sc,r in zip(SCENARIOS,result["results"])]
    return result
@app.post("/api/demo")
def demo():
    normal=[CallInput(visit_id="V09",key="1",utterance="समस्या: पानी लीक; लैंडमार्क: पार्क; 2 बजे",language="hi"),CallInput(visit_id="V10",key="1",utterance="Problem: AC not cooling; landmark: library; 4 PM")]
    result=run([CallInput.model_validate(s) for s in SCENARIOS]+normal)
    result["evaluation"]=[{"id":sc["id"],"name":sc["label"],"expected":sc["expected"],"actual":r["status"],"pass":sc["expected"]==r["status"]} for sc,r in zip(SCENARIOS,result["results"])]
    return result
app.mount("/",StaticFiles(directory=root/"web",html=True),name="web")
