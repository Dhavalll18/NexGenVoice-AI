"""Persist each isolated mock run in PostgreSQL and MongoDB; no fabricated success."""
import os
from pathlib import Path
from .engine import FIXTURES

SCHEMA=Path(__file__).resolve().parents[1]/"db/schema.sql"

def persist(result):
    errors=[]; statuses={"postgresql":"not configured","mongodb":"not configured"}
    pg=os.getenv("POSTGRES_DSN")
    if pg:
        try:
            import psycopg
            from psycopg.types.json import Jsonb
            run=result["run_id"]
            with psycopg.connect(pg,connect_timeout=5) as conn:
                with conn.cursor() as cur:
                    cur.execute(SCHEMA.read_text())
                    cur.execute("INSERT INTO simulation_runs(run_id,service_date) VALUES (%s,%s)",(run,result["date"]))
                    for t in FIXTURES["technicians"]: cur.execute("INSERT INTO technicians VALUES (%s,%s,%s)",(run,t["id"],t["name"]))
                    for v in FIXTURES["visits"]+FIXTURES["waiting_list"]: cur.execute("INSERT INTO customers VALUES (%s,%s,%s,%s)",(run,v["id"],v["customer"],v["id"] in result["opt_out"]))
                    for v in FIXTURES["visits"]: cur.execute("INSERT INTO visits VALUES (%s,%s,%s,%s,%s)",(run,v["id"],v["appliance"],v["technician"],v["slot"]))
                    for w in FIXTURES["waiting_list"]: cur.execute("INSERT INTO waiting_list VALUES (%s,%s,%s,%s,%s)",(run,w["id"],w["priority"],Jsonb(w["slots"]), "waiting" if any(x["id"]==w["id"] for x in result["waiting_list"]) else "offered"))
                    for r in result["results"]:
                        cur.execute("INSERT INTO call_responses VALUES (%s,%s,%s,%s,%s,%s)",(run,r["call"]["visit_id"],r["initial_key"],r["effective_key"],r["status"],r["reason"]))
                    for s in result["schedule"]:
                        cur.execute("INSERT INTO final_schedule VALUES (%s,%s,%s,%s,%s,%s,%s)",(run,result["date"],s["id"],s["technician"],s["slot"],s["status"],s["source"]))
            statuses["postgresql"]="saved"
        except Exception as exc:
            statuses["postgresql"]="failed";errors.append("PostgreSQL: "+type(exc).__name__)
    mongo=os.getenv("MONGO_URI")
    if mongo:
        try:
            from pymongo import MongoClient
            with MongoClient(mongo,serverSelectionTimeoutMS=5000) as client:
                coll=client[os.getenv("MONGO_DB","nexgenvoice")]["agent_calls"]
                coll.create_index([("run_id",1),("visit_id",1)],unique=True)
                for r in result["results"]:
                    coll.replace_one({"run_id":result["run_id"],"visit_id":r["call"]["visit_id"]},{"run_id":result["run_id"],"visit_id":r["call"]["visit_id"],"transcript":r["transcript"],"extracted_json":r.get("details",{}),"decision_logs":r["events"],"status":r["status"],"handoff":r["handoff"],"reason":r["reason"]},upsert=True)
            statuses["mongodb"]="saved"
        except Exception as exc:
            statuses["mongodb"]="failed";errors.append("MongoDB: "+type(exc).__name__)
    return {"stores":statuses,"errors":errors}
