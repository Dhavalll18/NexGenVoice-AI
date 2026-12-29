/* Controller integration in Node: simulated DOM & speech boundary, actual HTTP graph. */
const assert=require("node:assert/strict");
const fs=require("node:fs");
const vm=require("node:vm");
const core=require("../web/voice-core.js");
const base=process.env.VOICE_TEST_URL||"http://127.0.0.1:8099";
const delay=ms=>new Promise(r=>setTimeout(r,ms));
async function until(fn){for(let i=0;i<300;i++){if(fn())return;await delay(25)}throw Error("Timed out")}
(async()=>{
 const fixtures=await fetch(base+"/api/fixtures").then(r=>r.json());
 const make=()=>({textContent:"",innerHTML:"",value:"",hidden:false,disabled:false,dataset:{},children:[],classList:{toggle(){},contains(){return true}},append(...args){this.children.push(...args)},replaceChildren(){this.children=[]},addEventListener(){}});
 const elements=new Map();
 const v=id=>{if(!elements.has(id))elements.set(id,make());return elements.get(id)};
 const spoken=[];let rec,latest=null,activeResult=null,permissionRequests=0,tracksStopped=0,holdTts=false,savedEvidence=null;
 const sandbox={console,fixtures,latest:null,activeResult:null,busy:false,NexGenVoiceCore:core,setTimeout,clearTimeout,
    SpeechRecognition:class{start(){rec=this;this.onstart?.();this.onaudiostart?.()}abort(){}},
    navigator:{mediaDevices:{getUserMedia:async()=>{permissionRequests++;return{getTracks:()=>[{stop(){tracksStopped++}}]}}}},
    SpeechSynthesisUtterance:class{constructor(text){this.text=text}},
    speechSynthesis:{getVoices:()=>[],speak(u){spoken.push({text:u.text,lang:u.lang});if(!holdTts)setTimeout(()=>u.onend?.(),10)},cancel(){}},
    document:{getElementById:v,createElement:make,createTextNode:x=>x,querySelectorAll:()=>[],addEventListener(){}},
    addEventListener(){},downloadEvidence(_name,evidence){savedEvidence=evidence},stateLock(x){sandbox.busy=x},escapeHtml:x=>String(x),
    badge:x=>String(x),kind:()=>"",render(){latest=sandbox.latest;activeResult=sandbox.activeResult},
    api:(url,opts)=>fetch(base+url,opts).then(async r=>{if(!r.ok)throw Error(await r.text());return r.json()})};
 sandbox.window=sandbox;vm.createContext(sandbox);vm.runInContext(fs.readFileSync("web/voice.js","utf8"),sandbox);
 const cases=[];
 function setup(visit,lang,mode){v("voice-visit").value=visit;v("voice-language").value=lang;v(mode==="voice"?"voice-start":"voice-text-start").onclick()}
 async function say(text){await until(()=>v("voice-state").textContent==="Listening");rec.onresult({resultIndex:0,results:[Object.assign([{transcript:text}],{isFinal:true})]})}
 async function result(status){await until(()=>activeResult?.status===status && v("voice-state").textContent==="Completed"&&!sandbox.busy).catch(e=>{console.error(activeResult?.status,v("voice-state").textContent,v("voice-state-detail").textContent,sandbox.busy);throw e});assert.equal(activeResult.status,status)}
 setup("V01","en","voice");await say("three");await say("Problem AC not cooling landmark library four PM");await result("rescheduled");
 assert.equal(activeResult.assigned.slot,"16:00");assert.equal(activeResult.transcript[1].text,"three");assert(spoken.length>=3);cases.push("English two-turn speech -> actual reschedule");
 setup("V01","en","voice");await say("three");await say("AC note cooling Landmark library 4:00 PM");await result("rescheduled");
 assert.equal(activeResult.details.problem,"AC not cooling");assert.equal(activeResult.assigned.slot,"16:00");assert(activeResult.events.some(e=>e.message.includes("ASR correction")));cases.push("Exact reported Android ASR transcript -> actual reschedule; raw transcript retained");
 setup("V01","en","text");v("voice-message").value="3";v("voice-send").onclick();v("voice-message").value="Landmark library 4 PM";v("voice-send").onclick();
 await until(()=>activeResult?.status==="needs_clarification"&&v("voice-state").textContent==="Your turn"&&!sandbox.busy);
 assert.equal(v("voice-message").value,"");assert(!v("voice-input-area").hidden);
 v("voice-message").value="AC not cooling";v("voice-send").onclick();await result("rescheduled");cases.push("Clarification retains known slot/landmark and accepts issue-only reply");
 setup("V05","en","voice");await say("three");await say("AC not cooling Landmark library for PM");await result("rescheduled");
 assert.equal(activeResult.assigned.slot,"16:00");cases.push("Android homophone for PM -> actual reschedule");
 setup("V05","en","voice");await say("three");await say("AC note cooling Landmark library 4 p.m.");await result("rescheduled");
 assert.equal(activeResult.assigned.slot,"16:00");cases.push("Android dotted meridiem and note cooling -> actual reschedule");
 setup("V05","en","voice");await say("three");await say("AC not cooling Landmark library");await until(()=>!sandbox.busy&&v("voice-state").textContent==="Listening"&&activeResult?.status==="needs_clarification");
 assert.equal(v("voice-time-options").hidden,false);await say("4:00 p.m.");await result("rescheduled");assert.equal(activeResult.details.landmark,"library");cases.push("Time-only follow-up retains prior fields; actual reschedule");
 setup("V01","en","text");v("voice-message").value="3";v("voice-send").onclick();
 for(let i=0;i<3;i++){v("voice-message").value="Landmark library 4 PM";v("voice-send").onclick();await until(()=>activeResult?.status==="needs_clarification"&&!sandbox.busy&&(i===2?v("voice-state").textContent==="Review needed":v("voice-state").textContent==="Your turn"))}
 cases.push("Two clarification retries then final human review");
 setup("V05","en","voice");await until(()=>v("voice-state").textContent==="Listening");
 assert(permissionRequests>0&&tracksStopped===permissionRequests);assert(!v("voice-mic").hidden);
 let oldRec=rec;oldRec.onerror({error:"no-speech"});oldRec.onend?.();await until(()=>rec!==oldRec&&v("voice-state").textContent==="Listening");
 await say("three three three");await say("AC not cooling Landmark library 4 p.m.");await result("rescheduled");
 v("export-voice").onclick();assert(savedEvidence.speech_events.some(e=>e.event==="recognition-no-speech"));assert(savedEvidence.speech_events.some(e=>e.event==="audio-start"));assert.equal(activeResult.transcript[1].text,"three three three");
 cases.push("Initial permission warm-up, no-speech reconnect and repeated three -> real reschedule with diagnostics");
 setup("V05","en","voice");await until(()=>v("voice-state").textContent==="Listening");oldRec=rec;oldRec.onend();await until(()=>rec!==oldRec&&v("voice-state").textContent==="Listening");await say("I want to reschedule");await say("AC not cooling Landmark library 4 PM");await result("rescheduled");
 cases.push("Silent recognition end auto-reconnects; natural reschedule command works");
 setup("V05","en","voice");await say("tree");await until(()=>v("voice-state").textContent==="Listening"&&spoken.at(-1).text.includes("didn't catch"));await say("three");await say("AC not cooling Landmark library 4 PM");await result("rescheduled");
 cases.push("Unrecognized menu speech prompts again rather than finishing invalid");
 holdTts=true;setup("V05","en","voice");await until(()=>v("voice-state").textContent==="AI speaking");assert(!v("voice-mic").disabled);
 v("voice-mic").onclick();await until(()=>v("voice-state").textContent==="Listening");holdTts=false;
 await say("three");await say("AC not cooling Landmark library 4 PM");await result("rescheduled");
 cases.push("Speak now interrupts stuck initial TTS and activates recognition");
 setup("V05","en","voice");await until(()=>v("voice-state").textContent==="Listening");
 for(let i=0;i<3;i++){oldRec=rec;oldRec.onerror({error:"no-speech"});await until(()=>i===2?v("voice-state").textContent==="Your turn":rec!==oldRec&&v("voice-state").textContent==="Listening")}
 assert(v("voice-state-detail").textContent.includes("No speech detected"));assert(!v("voice-mic").disabled);
 v("voice-mic").onclick();await say("three");await say("AC not cooling Landmark library 4 PM");await result("rescheduled");
 cases.push("Retries bounded; manual recovery works after timeout");
 setup("V09","hi","voice");await say("एक");await say("समस्या पानी लीक लैंडमार्क पार्क दो बजे");await result("confirmed");
 assert.equal(activeResult.assigned.slot,"14:00");assert.equal(spoken.at(-1).lang,"hi-IN");cases.push("Hindi two-turn speech -> actual confirmation");
 setup("V01","en","voice");await until(()=>v("voice-state").textContent==="Listening");rec.onerror({error:"not-allowed"});
 assert(v("voice-state-detail").textContent.includes("Microphone unavailable"));v("voice-message").value="2";v("voice-send").onclick();await result("cancelled");cases.push("Permission denied -> typed cancellation");
 setup("V01","en","text");v("voice-message").value="Do not call me again";v("voice-send").onclick();await result("opt_out");cases.push("Opt-out -> actual human review");
 setup("V01","en","text");v("voice-no-answer").onclick();await result("no_answer");cases.push("No answer -> actual pending retry");
 setup("V01","en","text");v("voice-message").value="7";v("voice-send").onclick();await result("invalid_key");cases.push("Invalid key -> actual no-change decision");
 setup("V01","en","text");v("voice-stop").onclick();assert.equal(v("voice-state").textContent,"Ready");cases.push("End session -> returns to ready");
 console.log(JSON.stringify({passed:cases.length,cases,mode:"offline-rule",boundary:"Node controller with simulated DOM and speech events; real FastAPI/LangGraph through local HTTP. Physical microphone, speaker and browser rendering not verified."},null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
