import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from app.engine import simulate, FIXTURES
from app.models import CallInput
from app.intelligence import extract_offline, faq_retrieve
from app.main import app

CASES=json.loads((Path(__file__).resolve().parents[1]/"data/scenarios.json").read_text())
@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setenv("AI_MODE","offline")
    monkeypatch.delenv("POSTGRES_DSN",raising=False)
    monkeypatch.delenv("MONGO_URI",raising=False)

@pytest.mark.parametrize("case",CASES,ids=lambda c:c["label"])
def test_required(case):
    r=simulate([CallInput.model_validate(case)])
    assert r["results"][0]["status"]==case["expected"]
    assert r["results"][0]["initial_key"]==case["key"]
    assert len({(x["technician"],x["slot"]) for x in r["schedule"]})==len(r["schedule"])

def test_batch():
    r=simulate([CallInput.model_validate(c) for c in CASES])
    assert [x["status"] for x in r["results"]]==[c["expected"] for c in CASES]
    assert r["opt_out"]==["V08"]
    assert r["results"][2]["waitlist"]["id"]=="W01"
    assert len(r["schedule"])==10
    assert len({(x["technician"],x["slot"]) for x in r["schedule"]})==10
    assert r["results"][4]["alternatives"]

def test_positive_confirmation():
    r=simulate([CallInput(visit_id="V01",key="1",utterance="Problem: not draining; landmark: near library; 9 AM")])
    assert r["results"][0]["status"]=="confirmed"
    assert r["results"][0]["assigned"]["technician"]=="T01"

def test_reschedule_available_and_waitlist():
    r=simulate([CallInput(visit_id="V01",key="3",utterance="Problem: not draining; landmark: library; 4 PM")])
    assert r["results"][0]["status"]=="rescheduled"
    assert r["results"][0]["assigned"]["slot"]=="16:00"
    assert r["results"][0]["waitlist"]["id"]=="W01"
    assert r["results"][0]["waitlist"]["status"]=="waitlist_pending_confirmation"

def test_hindi_and_urgent():
    result=extract_offline("समस्या: पानी लीक; लैंडमार्क: पार्क; 2 बजे")
    assert result.problem=="पानी लीक" and result.preferred_slot=="14:00"
    # Hindi explicit landmark marker and safety detection.
    assert extract_offline("जलने की गंध आ रही है").urgent
    assert extract_offline("मुझे दोबारा कॉल मत करना").intent=="opt_out"

def test_known_faq():
    faq=faq_retrieve("What is the inspection charge?")
    assert faq["found"] and faq["source"]=="FAQ-01"
    assert not faq_retrieve("How much will the repair cost?")["found"]

def test_reprompt_and_cancel():
    r=simulate([CallInput(visit_id="V01",key="7",followup_key="2")])
    x=r["results"][0]
    assert x["initial_key"]=="7" and x["effective_key"]=="2" and x["status"]=="cancelled"
    assert any(t["text"]=="7" for t in x["transcript"])
def test_unknown_visit_and_duplicate():
    with pytest.raises(ValueError): simulate([CallInput(visit_id="unknown")])
    with pytest.raises(ValueError): simulate([CallInput(),CallInput()])
def test_consent_priority():
    r=simulate([CallInput(key="2",utterance="Do not call me again")])
    assert r["results"][0]["status"]=="opt_out" and r["opt_out"]==["V01"]
def test_no_invented_landmark():
    r=simulate([CallInput(key="1",utterance="Problem: not draining; 9 AM")])
    assert r["results"][0]["status"]=="needs_clarification"
def test_http_and_static():
    with TestClient(app) as c:
        assert c.get("/").status_code==200 and "NexGenVoice AI" in c.get("/").text
        assert c.get("/api/health").json()["graph"]=="LangGraph"
        result=c.post("/api/evaluate").json()
        assert all(e["pass"] for e in result["evaluation"])
        assert result["stores"]=={"postgresql":"not configured","mongodb":"not configured"}
        assert c.post("/api/simulate",json={"calls":[{"visit_id":"unknown"}]}).status_code==400
        assert c.post("/api/simulate",json={"calls":[]}).status_code==422

def test_complete_day():
    with TestClient(app) as c:
        r=c.post("/api/demo").json()
        assert len(r["results"])==10
        assert all(t["pass"] for t in r["evaluation"])
        assert [v["status"] for v in r["results"][-2:]]==["confirmed","confirmed"]
        assert len({(x["technician"],x["slot"]) for x in r["schedule"]})==len(r["schedule"])

@pytest.mark.parametrize("text,problem,landmark,slot",[
    ("Problem AC not cooling landmark library four PM","AC not cooling","library","16:00"),
    ("समस्या पानी लीक लैंडमार्क पार्क दो बजे","पानी लीक","पार्क","14:00"),
    ("Problem not draining landmark library 9:00 AM","not draining","library","09:00"),
    ("समस्या पानी लीक लैंडमार्क पार्क २ बजे","पानी लीक","पार्क","14:00"),
])
def test_spoken_details(text,problem,landmark,slot):
    result=extract_offline(text)
    assert (result.problem,result.landmark,result.preferred_slot)==(problem,landmark,slot)

def test_voice_choice_transcript_and_decision():
    r=simulate([CallInput(visit_id="V01",key="3",choice_transcript="three",utterance="Problem AC not cooling landmark library four PM")])
    assert r["results"][0]["status"]=="rescheduled"
    assert r["results"][0]["transcript"][1]["text"]=="three"

def test_voice_ambiguous_slot_and_negation():
    assert extract_offline("Problem leak landmark library 9 AM or 4 PM").preferred_slot is None
    assert extract_offline("Don't cancel my appointment").intent!="cancel"

@pytest.mark.parametrize("spoken,expected",[("Do not call me again","opt_out"),("There is a burning smell","urgent_handoff")])
def test_direct_voice_safety(spoken,expected):
    r=simulate([CallInput(key="voice",utterance=spoken,choice_transcript=spoken)])
    assert r["results"][0]["status"]==expected

def test_voice_files():
    with TestClient(app) as c:
        for path in ["/voice.js","/voice-core.js"]:
            assert c.get(path).status_code==200

def test_demo_metrics_and_evidence():
    with TestClient(app) as c:
        response=c.post("/api/demo")
        assert response.status_code == 200
        r=response.json()
        m=r["metrics"]
        assert m["calls"]==10 and m["double_bookings"]==0
        assert m["handoffs"]==sum(x["handoff"] for x in r["results"])
        assert m["waitlist_offers"]==sum(bool(x["waitlist"]) for x in r["results"])
        assert m["processing_ms"]>=0
        assert c.get("/api/health").json()["version"]=="1.2.2"

def test_mobile_asr_regression_exact_transcript():
    text="AC note cooling Landmark library 4:00 PM"
    r=simulate([CallInput(visit_id="V01",key="3",utterance=text)])
    a=r["results"][0]
    assert a["status"]=="rescheduled" and a["assigned"]["slot"]=="16:00"
    assert a["details"]["problem"]=="AC not cooling" and a["details"]["landmark"]=="library"
    assert any(t["text"]==text for t in a["transcript"])
    assert any("ASR correction" in e["message"] for e in a["events"])
    assert len({(x["technician"],x["slot"]) for x in r["schedule"]})==len(r["schedule"])

def test_asr_does_not_invent_missing_issue_or_time():
    from app.intelligence import normalize_speech
    assert normalize_speech("Please note cooling time")[0]=="Please note cooling time"
    r=simulate([CallInput(visit_id="V01",key="3",utterance="Landmark library 4 PM")])
    assert r["results"][0]["status"]=="needs_clarification"
    assert next(x for x in r["schedule"] if x["id"]=="V01")["slot"]=="09:00"
    assert not r["results"][0]["waitlist"]

@pytest.mark.parametrize("spoken",[
    "AC not cooling Landmark library for PM",
    "AC not cooling Landmark library 4:00 p.m.",
    "AC note cooling Landmark library 4 p.m.",
    "AC not cooling Landmark library four P M",
])
def test_reported_android_meridiem(spoken):
    result=simulate([CallInput(visit_id="V05",key="3",utterance=spoken)])
    a=result["results"][0]
    assert a["status"]=="rescheduled" and a["assigned"]["slot"]=="16:00"
    assert a["details"]["problem"]=="AC not cooling" and a["details"]["landmark"]=="library"
    assert any(t["text"]==spoken for t in a["transcript"])
    assert any("ASR correction" in e["message"] for e in a["events"])

def test_single_field_clarification_carries_context():
    initial="AC not cooling Landmark library"
    first=simulate([CallInput(visit_id="V05",key="3",utterance=initial)])["results"][0]
    assert first["status"]=="needs_clarification"
    r=simulate([CallInput(visit_id="V05",key="3",utterance="4:00 p.m.",previous_utterances=[initial])])
    a=r["results"][0]
    assert a["status"]=="rescheduled" and a["assigned"]["slot"]=="16:00"
    assert a["details"]["problem"]=="AC not cooling" and a["details"]["landmark"]=="library"
    assert any(t["text"]==initial for t in a["transcript"])
    assert any("Retained customer-provided" in e["message"] for e in a["events"])

def test_missing_problem_only():
    first="Landmark library 4 PM"
    a=simulate([CallInput(visit_id="V05",key="3",utterance=first)])["results"][0]
    assert a["response"]=="What is the appliance issue?"
    a=simulate([CallInput(visit_id="V05",key="3",utterance="AC not cooling",previous_utterances=[first])])["results"][0]
    assert a["status"]=="rescheduled" and a["assigned"]["slot"]=="16:00"

@pytest.mark.parametrize("spoken",["not 4 PM","maybe 4 p.m.","4:30 p.m.","9 AM or 4 p.m."])
def test_ambiguous_correction_never_inherits_old_slot(spoken):
    r=simulate([CallInput(visit_id="V05",key="3",utterance=spoken,previous_utterances=["Landmark library 4 PM"])])
    assert r["results"][0]["status"]=="needs_clarification"
    assert next(v for v in r["schedule"] if v["id"]=="V05")["slot"]=="14:00"
    assert not r["results"][0]["waitlist"]

def test_time_only_without_context_not_enough():
    a=simulate([CallInput(visit_id="V05",key="3",utterance="4:00 p.m.")])["results"][0]
    assert a["status"]=="needs_clarification" and a["details"]["preferred_slot"]=="16:00"

def test_prior_opt_out_and_urgency_not_lost():
    for prior,expected in [("Stop calling me","opt_out"),("There is a burning smell","urgent_handoff")]:
        a=simulate([CallInput(visit_id="V05",key="3",utterance="AC not cooling Landmark library 4 PM",previous_utterances=[prior])])["results"][0]
        assert a["status"]==expected
