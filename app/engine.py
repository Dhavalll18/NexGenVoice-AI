"""LangGraph orchestration; scheduling decisions are deterministic, never delegated to an LLM."""
from __future__ import annotations
import json
from pathlib import Path
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from uuid import uuid4
from typing import TypedDict, Any
from copy import deepcopy
from .models import CallInput
from .intelligence import extract_details, faq_retrieve, normalize_speech, merge_clarifications, SLOTS
from langgraph.graph import StateGraph, START, END

ROOT=Path(__file__).resolve().parents[1]
FIXTURES=json.loads((ROOT/"data/fixtures.json").read_text(encoding="utf-8"))

class Context:
    def __init__(self):
        self.run_id=str(uuid4())
        self.date=(datetime.now(ZoneInfo("Asia/Kolkata")).date()+timedelta(days=1)).isoformat()
        self.visits={v["id"]:dict(v) for v in FIXTURES["visits"]}
        self.technicians=deepcopy(FIXTURES["technicians"])
        self.waiting=deepcopy(FIXTURES["waiting_list"])
        self.schedule=[{**v,"status":"pending","source":"original"} for v in FIXTURES["visits"]]
        self.opt_out=set()
        self.results=[]
    def row(self,visit):
        return next((r for r in self.schedule if r["id"]==visit),None)
    def free_options(self,slot=None,exclude=None):
        used={(r["technician"],r["slot"]) for r in self.schedule if r["id"]!=exclude}
        return [(t["id"],s) for s in SLOTS for t in self.technicians if (slot is None or slot==s) and (t["id"],s) not in used]
    def release(self,visit):
        row=self.row(visit)
        if row: self.schedule.remove(row)
        return row
    def fill(self,slot,technician):
        if (technician,slot) not in self.free_options(slot): return None
        eligible=[w for w in self.waiting if slot in w["slots"]]
        if not eligible: return None
        w=min(eligible,key=lambda w:w["priority"])
        self.waiting.remove(w)
        booked={"id":w["id"],"customer":w["customer"],"appliance":w["appliance"],"technician":technician,"slot":slot,"status":"waitlist_pending_confirmation","source":"waiting_list"}
        self.schedule.append(booked)
        return booked

class State(TypedDict,total=False):
    call: dict
    context: Any
    response: str
    initial_key: str|None
    effective_key: str|None
    status: str
    reason: str
    details: dict
    faq: dict|None
    handoff: bool
    events: list[dict]
    transcript: list[dict]
    assigned: dict|None
    alternatives: list[dict]
    waitlist: dict|None
    model: str

def event(s,agent,message):
    return [*s.get("events",[]),{"agent":agent,"message":message}]

def calling(s:State):
    c=s["call"];ctx=s["context"];vid=c["visit_id"];key=c.get("key")
    hi=c.get("language")=="hi"
    prompt="कल की विज़िट: पुष्टि के लिए 1, रद्द करने के लिए 2, समय बदलने के लिए 3 दबाएँ।" if hi else "Press 1 to confirm tomorrow’s visit, 2 to cancel, 3 to reschedule."
    transcript=[{"speaker":"agent","text":prompt},{"speaker":"customer","text":c.get("choice_transcript") or (str(key) if key is not None else "[no answer]")}]
    effective=key
    if key not in ("1","2","3",None) and c.get("followup_key") in ("1","2","3"):
        effective=c["followup_key"]
        transcript += [{"speaker":"agent","text":"Invalid key. Please press 1, 2, or 3."},{"speaker":"customer","text":effective}]
    if effective in ("1","2","3"):
        messages={"1":("Thank you. Let us confirm your details.","धन्यवाद। विवरण की पुष्टि करते हैं।"),"2":("I will process your cancellation.","मैं आपकी विज़िट रद्द करने की प्रक्रिया शुरू कर रहा हूँ।"),"3":("Let us find a suitable alternative slot.","चलिए दूसरा समय ढूँढते हैं।")}
        transcript.append({"speaker":"agent","text":messages[effective][1 if hi else 0]})
    return {"initial_key":key,"effective_key":effective,"events":event(s,"Calling agent",f"Recorded initial input: {key!r}; effective: {effective!r}"),"transcript":transcript}

def details(s:State):
    c=s["call"];text=c.get("utterance","");previous=c.get("previous_utterances",[]);d,mode=extract_details(text);d,carried=merge_clarifications(previous,d,text);faq=faq_retrieve(d.question)
    tr=list(s["transcript"]);hi=c.get("language")=="hi"
    tr += [{"speaker":"agent","text":"कृपया समस्या, लैंडमार्क और पसंदीदा समय बताएं।" if hi else "Please tell me the appliance issue, address landmark, and preferred time."}]
    for prior in previous: tr += [{"speaker":"customer","text":prior}]
    if text: tr += [{"speaker":"customer","text":text}]
    if faq: tr += [{"speaker":"agent","text":faq["answer"]}]
    _, corrections = normalize_speech(text)
    audit_message = f"Structured details extracted using {mode}; FAQ {'matched' if faq and faq['found'] else 'not matched' if faq else 'not requested'}"
    if carried: audit_message += "; Retained customer-provided clarification context: " + ", ".join(carried)
    if corrections and mode.startswith("offline"):
        audit_message += "; ASR correction: " + "; ".join(corrections) + "; original transcript retained"
    return {"details":d.model_dump(),"model":mode,"faq":faq,"transcript":tr,"events":event(s,"Detail agent",audit_message)}

def decide(s:State):
    ctx=s["context"];c=s["call"];vid=c["visit_id"];key=s["effective_key"];d=s.get("details",{});row=ctx.row(vid)
    status,reason,response,handoff="pending","","",False
    assigned=None;waiting=None;alts=[]
    hi=c.get("language")=="hi"
    def say(en,hindi): return hindi if hi else en
    def release_and_fill():
        old=ctx.release(vid)
        return ctx.fill(old["slot"],old["technician"]) if old else None
    if vid in ctx.opt_out or d.get("intent")=="opt_out":
        ctx.opt_out.add(vid)
        status,reason,response,handoff="opt_out","Customer withdrew contact consent; booking held for manual review.",say("I will stop automated calls; a human will review your visit.","स्वचालित कॉल बंद कर दी जाएँगी।"),True
    elif d.get("urgent"):
        status,reason,response,handoff="urgent_handoff","Potential appliance hazard requires immediate human review.",say("I have flagged this as urgent for a human specialist. Do not use the appliance if unsafe.","यह मामला तुरंत मानव विशेषज्ञ को भेजा गया है।"),True
    elif key is None:
        status,reason,response="no_answer","No answer; retain booking pending a consent-aware retry.",say("No answer; visit remains pending.","उत्तर नहीं मिला।")
    elif key not in ("1","2","3"):
        status,reason,response,handoff="invalid_key","Invalid key recorded; retry requested before any schedule change.",say("Please press 1, 2 or 3. No schedule change made.","कृपया 1, 2 या 3 दबाएँ।"),True
    elif key=="2" or d.get("intent")=="cancel":
        waiting=release_and_fill()
        status,reason,response="cancelled","Customer cancelled; released slot offered to eligible waiting customer.",say("Your visit is cancelled.","आपकी विज़िट रद्द कर दी गई है।")
    elif s.get("faq") and not s["faq"]["found"]:
        status,reason,response,handoff="unknown_faq","Requested repair information not present in verified FAQ.",say("A human specialist will follow up; no price was invented.","मानव विशेषज्ञ जानकारी देंगे।"),True
    elif d.get("intent")=="unclear" or not d.get("preferred_slot"):
        status,reason,response,handoff="needs_clarification","Preferred time missing or ambiguous; retain current reservation.",say("Please confirm an exact available time: 9 AM, 10 AM, 2 PM or 4 PM.","कृपया सही समय चुनें: 9, 10, 2 या 4 बजे।"),True
    elif not d.get("problem") or not d.get("landmark"):
        if d.get("problem"):
            prompt=say("What is the nearby landmark?","नज़दीकी लैंडमार्क क्या है?")
        elif d.get("landmark"):
            prompt=say("What is the appliance issue?","उपकरण में क्या समस्या है?")
        else:
            prompt=say("Please share the appliance issue and a landmark.","कृपया समस्या और लैंडमार्क बताएं।")
        status,reason,response,handoff="needs_clarification","Problem or landmark missing; no invented details.",prompt,True
    elif row is None:
        status,reason,response,handoff="needs_clarification","No active reservation exists for this visit.",say("A human will check your reservation.","मानव विशेषज्ञ बुकिंग की जाँच करेंगे।"),True
    else:
        slot=d["preferred_slot"]
        options=ctx.free_options(slot,exclude=vid)
        if not options:
            status,reason,response,handoff="slot_conflict","No technician available for the requested slot; original reservation retained.",say("That time is fully booked. Please choose an available alternative.","यह समय उपलब्ध नहीं है। कृपया दूसरा समय चुनें।"),True
            alts=[{"technician":t,"slot":sl} for t,sl in ctx.free_options(exclude=vid)][:4]
        else:
            original=dict(row)
            preferred=next(((t,sl) for t,sl in options if t==row["technician"]),options[0])
            row.update(technician=preferred[0],slot=preferred[1],status="confirmed")
            if (original["technician"],original["slot"])!=preferred:
                waiting=ctx.fill(original["slot"],original["technician"])
            assigned=dict(row)
            status="rescheduled" if key=="3" or (original["technician"],original["slot"])!=preferred else "confirmed"
            reason="Confirmed structured details and reserved a conflict-free technician slot."
            display_time=datetime.strptime(slot,"%H:%M").strftime("%I:%M %p").lstrip("0")
            response=say(f"Your visit is booked for {display_time}.",f"आपकी विज़िट {display_time} पर बुक है।")
    # Hold ambiguous reservations while labelling them for the operator.
    if row and status not in ("cancelled","confirmed","rescheduled"):
        row["status"]="human_review" if handoff else "pending_retry"
    return {"status":status,"reason":reason,"response":response,"handoff":handoff,"assigned":assigned,"alternatives":alts,"waitlist":waiting,"events":event(s,"Decision agent",reason),"transcript":[*s["transcript"],{"speaker":"agent","text":response}]}

def human(s:State):
    return {"events":event(s,"Human handoff","Escalation recorded with reason; no unsupported booking or pricing claim.")}

def route_after_call(s:State):
    key=s["effective_key"]
    # Even a cancellation/disconnect can carry an opt-out or urgent message.
    return "detail" if key in ("1","3") or s["call"].get("utterance") else "decision"

def route_after_decision(s:State): return "human" if s["handoff"] else END

def build_graph():
    g=StateGraph(State)
    g.add_node("calling",calling);g.add_node("detail",details);g.add_node("decision",decide);g.add_node("human",human)
    g.add_edge(START,"calling")
    g.add_conditional_edges("calling",route_after_call,{"detail":"detail","decision":"decision"})
    g.add_edge("detail","decision")
    g.add_conditional_edges("decision",route_after_decision,{"human":"human",END:END})
    g.add_edge("human",END)
    return g.compile()
GRAPH=build_graph()
def simulate(calls:list[CallInput]):
    ctx=Context()
    seen=set()
    for c in calls:
        if c.visit_id not in ctx.visits: raise ValueError(f"Unknown visit: {c.visit_id}")
        if c.visit_id in seen: raise ValueError("One response per original visit per simulation; retry is represented with followup_key")
        seen.add(c.visit_id)
        result=GRAPH.invoke({"call":c.model_dump(),"context":ctx,"events":[],"transcript":[],"handoff":False,"details":{},"model":"not-used"},config={"tags":["nexgenvoice","mock-data"],"metadata":{"run_id":ctx.run_id,"visit_id":c.visit_id}})
        public={k:v for k,v in result.items() if k!="context"}
        ctx.results.append(public)
    assert len({(r["technician"],r["slot"]) for r in ctx.schedule})==len(ctx.schedule), "Double booking detected"
    schedule=sorted(ctx.schedule,key=lambda r:(r["technician"],r["slot"]))
    return {"run_id":ctx.run_id,"date":ctx.date,"engine":"LangGraph","results":ctx.results,"schedule":schedule,"waiting_list":ctx.waiting,"opt_out":sorted(ctx.opt_out)}
