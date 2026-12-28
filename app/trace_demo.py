"""Create and verify two real LangSmith traces using the configured account.
Only synthetic booking inputs are traced, never a real phone or personal details.
"""
import argparse
import os
import time
from langsmith import traceable,Client,get_current_run_tree
from .engine import simulate
from .models import CallInput

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-urls",action="store_true",help="Print verification status only, for public CI logs.")
    parser.add_argument("--require-gemini",action="store_true",help="Reject offline/model-error fallback on the success trace.")
    args=parser.parse_args()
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
        if result["results"][0]["status"]!="confirmed":
            raise RuntimeError("Expected confirmed visit")
        if args.require_gemini and result["results"][0]["model"]!="gemini":
            raise RuntimeError("Live Gemini extraction was not verified")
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
                if args.no_urls:
                    print(label.capitalize()+" trace verified by LangSmith.")
                else:
                    print(label.capitalize()+" trace URL:",client.get_run_url(run=trace,project_name=project))
                break
            except Exception:
                if attempt==3:
                    raise SystemExit(label.capitalize()+" trace could not be verified by LangSmith.") from None
                else:
                    time.sleep(2)
if __name__=="__main__":
    main()
