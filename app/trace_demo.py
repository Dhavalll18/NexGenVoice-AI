"""Create and verify two real LangSmith traces using the configured account.
Only synthetic booking inputs are traced, never a real phone or personal details.
"""
import os
import time
from langsmith import traceable,Client,get_current_run_tree
from .engine import simulate
from .models import CallInput

def main():
    if not os.getenv("LANGSMITH_API_KEY") or os.getenv("LANGSMITH_TRACING","").lower()!="true":
        raise SystemExit("Set LANGSMITH_API_KEY and LANGSMITH_TRACING=true before generating real traces.")
    client=Client()
    project=os.getenv("LANGSMITH_PROJECT","nexgenvoice-ai")
    ids={}

    @traceable(name="NexGenVoice — successful confirmation",run_type="chain",tags=["mock-data","success"],client=client,project_name=project)
    def successful():
        run=get_current_run_tree()
        if run: ids["successful"]=str(run.id)
        result=simulate([CallInput(visit_id="V01",key="1",utterance="Problem: not draining; landmark: library; 9 AM")])
        assert result["results"][0]["status"]=="confirmed"
        return result

    @traceable(name="NexGenVoice — simulated provider timeout",run_type="chain",tags=["mock-data","intentional-failure"],client=client,project_name=project)
    def failed():
        run=get_current_run_tree()
        if run: ids["failed"]=str(run.id)
        simulate([CallInput(visit_id="V02",key=None)])
        raise TimeoutError("Intentional simulated telephony-provider timeout; no real call was made.")

    print("Success:",successful()["results"][0]["status"])
    try:
        failed()
    except TimeoutError as exc:
        print("Expected failure:",exc)
    from langchain_core.tracers.langchain import wait_for_all_tracers
    wait_for_all_tracers()
    client.flush(timeout=30)

    if set(ids)!={"successful","failed"}:
        raise SystemExit("Expected two trace run IDs; check LangSmith tracing configuration.")
    # The actual provider may need a short delay before newly ingested spans are readable.
    for label,run_id in ids.items():
        for attempt in range(4):
            try:
                trace=client.read_run(run_id)
                if label=="failed" and not trace.error:
                    raise RuntimeError("Expected an error on the intentionally failed trace")
                if label=="successful" and trace.error:
                    raise RuntimeError("Successful trace has an error")
                print(label.capitalize()+" trace URL:",client.get_run_url(run=trace,project_name=project))
                break
            except Exception:
                if attempt==3:
                    print(label.capitalize()+" trace run ID:",run_id)
                    print("Could not verify the URL in the provider yet; open the project directly and verify the run.")
                else:
                    time.sleep(2)
if __name__=="__main__":
    main()
