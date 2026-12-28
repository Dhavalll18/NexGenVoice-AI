"""Integration smoke test for actual configured databases. Synthetic data only."""
import json
import os
from pathlib import Path
import psycopg
from pymongo import MongoClient
from .main import demo

def verify():
    if not os.getenv("POSTGRES_DSN") or not os.getenv("MONGO_URI"):
        raise SystemExit("Set POSTGRES_DSN and MONGO_URI to dedicated local or test databases.")
    result=demo()
    assert result["stores"]=={"postgresql":"saved","mongodb":"saved"},(result["stores"],result["errors"])
    run_id=result["run_id"]
    with psycopg.connect(os.environ["POSTGRES_DSN"]) as conn:
        with conn.cursor() as cur:
            cur.execute("SHOW server_version")
            pg_version=cur.fetchone()[0]
            counts={}
            for table in ("customers","visits","technicians","waiting_list","call_responses","final_schedule"):
                cur.execute(f"SELECT COUNT(*) FROM {table} WHERE run_id=%s",(run_id,))
                counts[table]=cur.fetchone()[0]
            assert counts=={"customers":14,"visits":10,"technicians":3,"waiting_list":4,"call_responses":10,"final_schedule":10}
            cur.execute("SELECT technician_id, slot, count(*) FROM final_schedule WHERE run_id=%s GROUP BY technician_id,slot HAVING count(*)>1",(run_id,))
            assert not cur.fetchall()
            try:
                with conn.transaction():
                    cur.execute("INSERT INTO final_schedule VALUES (%s,%s,'V03','T01','09:00','confirmed','original')",(run_id,result["date"]))
            except psycopg.errors.UniqueViolation as exc:
                constraint=exc.diag.constraint_name
            else:
                raise AssertionError("Duplicate booking was not rejected")
    with MongoClient(os.environ["MONGO_URI"],serverSelectionTimeoutMS=5000) as client:
        coll=client[os.getenv("MONGO_DB","nexgenvoice")]["agent_calls"]
        query={"run_id":run_id}
        document_count=coll.count_documents(query)
        handoffs=coll.count_documents({**query,"handoff":True})
        example=coll.find_one({**query,"visit_id":"V06"},{"_id":0,"run_id":0})
        mongo_version=client.server_info()["version"]
        assert document_count==10 and handoffs==6 and example["status"]=="urgent_handoff"
    assert all(x["pass"] for x in result["evaluation"])
    return {"status":"verified","ai_mode":"offline-rule","postgresql":{"version":pg_version,"persisted_rows":counts,"duplicate_insert_rejected":True,"constraint":constraint},"mongodb":{"version":mongo_version,"call_documents":document_count,"human_handoffs":handoffs,"example_document":example},"required_cases_passed":8,"total_calls":10}

if __name__=="__main__":
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
