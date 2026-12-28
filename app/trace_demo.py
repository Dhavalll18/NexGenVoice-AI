"""Generate real LangSmith traces from your own configured account.
One successful flow and one deliberately simulated transport failure, explicitly labelled.
"""
import os
from langsmith import traceable,Client
from .engine import simulate
from .models import CallInput

@traceable(name="NexGenVoice — successful confirmation",run_type="chain",tags=["mock-data","success"])
def successful():
    return simulate([CallInput(visit_id="V01",key="1",utterance="Problem: not draining; landmark: library; 9 AM")])

@traceable(name="NexGenVoice — simulated provider timeout",run_type="chain",tags=["mock-data","intentional-failure"])
def failed():
    simulate([CallInput(visit_id="V02",key=None)])
    raise TimeoutError("Intentional simulated telephony-provider timeout; no real call was made.")

def main():
    if not os.getenv("LANGSMITH_API_KEY") or os.getenv("LANGSMITH_TRACING","").lower()!="true":
        raise SystemExit("Set LANGSMITH_API_KEY and LANGSMITH_TRACING=true before generating real traces.")
    print("Success:",successful()["results"][0]["status"])
    try: failed()
    except TimeoutError as exc: print("Expected failure:",exc)
    from langchain_core.tracers.langchain import wait_for_all_tracers
    wait_for_all_tracers()
    print("Open your LangSmith project:",os.getenv("LANGSMITH_PROJECT","nexgenvoice-ai"),"and copy the actual successful and failed run links.")
if __name__=="__main__":main()
