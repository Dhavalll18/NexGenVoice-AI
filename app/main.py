from pathlib import Path
import os, json
from time import perf_counter
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from .models import CallInput, SimulationRequest
# Hosting an intentionally public mock demo must never activate external stores or model API calls.
if os.getenv('PUBLIC_DEMO') == '1':
    for key in ('AI_MODE', 'LANGSMITH_TRACING', 'LANGCHAIN_TRACING_V2'):
        os.environ[key] = 'offline' if key == 'AI_MODE' else 'false'
    for key in ('GOOGLE_API_KEY', 'LANGSMITH_API_KEY', 'LANGCHAIN_API_KEY', 'POSTGRES_DSN', 'MONGO_URI'):
        os.environ.pop(key, None)
from .engine import simulate, FIXTURES
from .storage import persist
root=Path(__file__).resolve().parents[1]
app=FastAPI(title="NexGenVoice AI",version="1.2.1",description="Mock field-service voice-agent workflow. No real calls are placed.")
SCENARIOS=json.loads((root/"data/scenarios.json").read_text(encoding="utf-8"))

def run(calls):
    started=perf_counter()
    try: result=simulate(calls)
    except ValueError as exc: raise HTTPException(400,detail=str(exc))
    result.update(persist(result))
    result['metrics'] = {
        'processing_ms': round((perf_counter()-started)*1000, 2),
        'calls': len(result['results']),
        'handoffs': sum(bool(r['handoff']) for r in result['results']),
        'waitlist_offers': sum(bool(r['waitlist']) for r in result['results']),
        'double_bookings': len(result['schedule']) - len({(r['technician'],r['slot']) for r in result['schedule']}),
    }
    return result

@app.get("/api/health")
def health():
    return {"status":"ready","graph":"LangGraph","public_demo":os.getenv("PUBLIC_DEMO")=="1","version":"1.2.1","ai_mode":"gemini" if os.getenv("AI_MODE")=="gemini" and os.getenv("GOOGLE_API_KEY") else "offline-rule","postgres_configured":bool(os.getenv("POSTGRES_DSN")),"mongo_configured":bool(os.getenv("MONGO_URI")),"langsmith_configured":bool(os.getenv("LANGSMITH_API_KEY"))}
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
