(() => {
  "use strict";
  const v=id=>document.getElementById(id);
  const core=window.NexGenVoiceCore;
  const Recognition=window.SpeechRecognition||window.webkitSpeechRecognition;
  const canSpeak=!!window.speechSynthesis && !!window.SpeechSynthesisUtterance;
  let session=null, recognition=null, utterance=null, timer=null, generation=0;
  const labels={idle:"Ready",awaiting:"Your turn",speaking:"AI speaking",listening:"Listening",processing:"Agents working",done:"Completed",review:"Review needed",error:"Needs attention"};
  const talkable=()=>session && ["menu","details"].includes(session.stage);
  const tr=(en,hi)=>session?.language==="hi"?hi:en;
  function status(state,detail) {
    v("voice-state").textContent=labels[state];v("voice-orb").dataset.state=state;v("voice-state-detail").textContent=detail;
    if(session)session.state=state;
    controls();
  }
  function controls(){
    const active=!!session&&!["done","ended"].includes(session.stage);
    v("voice").classList.toggle("in-session",active);
    v("voice").classList.toggle("has-result",!!session?.evidence);
    const awaiting=talkable();
    const processing=session?.stage==="processing";
    v("voice-start").disabled=!fixtures||active||!canSpeak&&!Recognition;
    v("voice-text-start").disabled=!fixtures||active;
    v("voice-visit").disabled=!fixtures||active;v("voice-language").disabled=active;
    v("voice-stop").hidden=!active;v("voice-stop").disabled=processing;
    v("voice-input-area").hidden=!awaiting;v("voice-keypad").hidden=session?.stage!=="menu";
    v("voice-time-options").hidden=!(awaiting && session?.stage==="details" && session?.missingTime);
    v("voice-listen").disabled=!awaiting||!Recognition||session?.state==="speaking"||session?.state==="listening";
    v("voice-send").disabled=!awaiting;v("voice-replay").disabled=!canSpeak||!session?.lastReply||processing||session?.state==="listening"||session?.state==="speaking";
    ["menu","details","result"].forEach((step,i)=>{
      const el=v("voice-step-"+step);
      const n={menu:0,details:1,processing:2,done:2,ended:-1}[session?.stage]??-1;
      el.classList.toggle("active",i===n); el.classList.toggle("complete",i<n);
    });
  }
  function stopAudio(){
    generation++;
    if(timer){clearTimeout(timer);timer=null}
    if(recognition){const r=recognition;recognition=null;try{r.abort()}catch{}}
    if(utterance){utterance=null;try{window.speechSynthesis.cancel()}catch{}}
    v("voice-interim").textContent="";
  }
  function append(speaker,text){
    const el=document.createElement("div");el.className="bubble"+(speaker==="customer"?" customer":"");
    const title=document.createElement("small");title.textContent=speaker==="customer"?"Customer":"NexGenVoice AI";
    el.append(title,document.createTextNode(text));v("voice-log").append(el);v("voice-log").scrollTop=v("voice-log").scrollHeight;
    if(speaker==="agent")session.lastReply=text;
  }
  function waitForInput(detail){
    if(!talkable()&&session?.evidence?.backend_result?.results?.[0]?.status==="needs_clarification"){
      status("review",tr("Original appointment unchanged. Human review needed.","पुरानी बुकिंग नहीं बदली। मानव समीक्षा आवश्यक है।"));return;
    }
    status(talkable()?"awaiting":"done",detail|| (talkable()?tr("Speak or type your response.","बोलकर या लिखकर जवाब दें।"):"Call complete. Start another anytime."));
  }
  function speak(text,autoListen=false,force=false){
    stopAudio();
    if(!canSpeak||(!force&&session.mode!=="voice")){waitForInput();return}
    const token=generation;
    try{
      const u=new SpeechSynthesisUtterance(text);utterance=u;u.lang=session.language==="hi"?"hi-IN":"en-IN";u.rate=.96;
      const lang=u.lang.slice(0,2);const voices=speechSynthesis.getVoices();
      const chosen=voices.find(x=>x.lang===u.lang)||voices.find(x=>x.lang.toLowerCase().startsWith(lang));
      if(chosen)u.voice=chosen;
      let finish=(ok)=>{
        if(token!==generation||utterance!==u)return;
        utterance=null;clearTimeout(timer);timer=null;
        if(ok&&autoListen&&talkable()&&Recognition)listen();
        else waitForInput(!ok?"Audio playback unavailable. You can still read and type.":undefined);
      };
      u.onend=()=>finish(true);u.onerror=()=>finish(false);
      status("speaking",tr("AI is speaking…","AI बोल रहा है…"));
      timer=setTimeout(()=>{if(token===generation){stopAudio();waitForInput("Audio timed out. Use text or try Listen.")}},25000);
      speechSynthesis.speak(u);
    }catch{stopAudio();waitForInput("Audio playback unavailable. Use the transcript.")}
  }
  function listen(){
    if(!talkable()||!Recognition)return;
    stopAudio();const token=generation;
    try{
      const r=new Recognition();recognition=r;r.lang=session.language==="hi"?"hi-IN":"en-IN";r.interimResults=true;r.continuous=false;
      r.onstart=()=>{if(recognition===r&&token===generation)status("listening",tr("Listening. Speak clearly.","सुन रहे हैं। साफ़ बोलें।"))};
      r.onresult=e=>{
        if(recognition!==r||token!==generation)return;
        let final="",interim="";
        for(let i=e.resultIndex;i<e.results.length;i++){const item=e.results[i];if(item.isFinal)final+=item[0].transcript;else interim+=item[0].transcript}
        v("voice-interim").textContent=interim;
        if(final.trim()){v("voice-message").value=final.trim();accept(final.trim(),false,"speech_recognition")}
      };
      r.onerror=e=>{if(recognition===r&&token===generation){stopAudio();waitForInput("Microphone unavailable ("+e.error+"). Retry Listen or type your answer.")}};
      r.onend=()=>{if(recognition===r&&token===generation){stopAudio();waitForInput("No speech captured. Retry Listen, use keypad or type.")}};
      status("listening","Requesting microphone access…");
      timer=setTimeout(()=>{if(token===generation){stopAudio();waitForInput("Listening timed out. Try again or type.")}},20000);
      r.start();
    }catch{stopAudio();waitForInput("Microphone could not start. Use typed input instead.")}
  }
  function start(mode){
    if(!fixtures||session&& !["done","ended"].includes(session.stage))return;
    stopAudio();
    session={visit_id:v("voice-visit").value,language:v("voice-language").value,mode,stage:"menu",state:"awaiting",choice:null,lastReply:"",turns:[],speechInputs:0,attempts:[],detailTurns:[],missingTime:false,startedAt:new Date().toISOString(),evidence:null};
    v("voice-log").replaceChildren();v("voice-result").hidden=true;v("voice-inspection").hidden=true;v("voice-inspection").open=false;v("voice-export-actions").hidden=true;v("voice-message").value="";
    v("voice-message").placeholder=tr("Confirm, cancel or reschedule","एक, दो या तीन बोलें");
    const prompt=core.prompts[session.language].menu;append("agent",prompt);speak(prompt,mode==="voice");
  }
  function accept(raw,noAnswer=false,source="typed"){
    if(!talkable()||(!noAnswer&&!raw.trim()))return;
    if(busy){waitForInput("Another agent run is in progress. Wait and submit again.");return}
    session.turns.push({stage:session.stage,source:noAnswer?"no_answer":source,text:raw});
    if(source==="speech_recognition")session.speechInputs++;
    stopAudio();v("voice-message").value="";
    if(session.stage==="menu"){
      const choice=core.parseMenu(noAnswer?"":raw);session.choice=choice;
      append("customer",noAnswer?"[No answer]":raw);
      if(["1","3"].includes(choice.key)){
        session.stage="details";v("voice-message").placeholder=core.prompts[session.language].detailPlaceholder;
        const prompt=core.prompts[session.language].details;append("agent",prompt);speak(prompt,session.mode==="voice");
      }else submitGraph(choice.utterance);
    }else{
      append("customer",raw);submitGraph(raw);
    }
  }
  async function submitGraph(message){
    const s=session;const previous=s.detailTurns.slice(-2);s.detailTurns.push(message);s.stage="processing";stateLock(true);status("processing","Checking your request…");
    try{
      const result=await api("/api/simulate",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({calls:[{visit_id:s.visit_id,language:s.language,key:s.choice.key,choice_transcript:s.choice.choice_transcript,utterance:message,previous_utterances:previous}]})});
      latest=result;activeResult=result.results[0];render();
      const a=activeResult;
      const retry=a.status==="needs_clarification" && ["1","3"].includes(s.choice.key)
          && (!a.details?.problem || !a.details?.landmark || !a.details?.preferred_slot)
          && s.attempts.length<2;
      s.attempts.push(result);
      s.stage=retry?"details":"done";s.missingTime=retry&&!a.details?.preferred_slot;
      s.evidence={scope:"Synthetic browser conversation; speech event source is client-reported, not independent proof of physical audio",started_at:s.startedAt,completed_at:new Date().toISOString(),mode:s.mode,language:s.language,visit_id:s.visit_id,speech_recognition_turns:s.speechInputs,input_turns:s.turns,backend_attempts:s.attempts,backend_result:result};
      v("voice-export-actions").hidden=false;
      const reply=[a.faq?.answer,a.response].filter(Boolean).join(" ");
      const finalClarification=a.status==="needs_clarification"&&!retry;
      const finalMessage=finalClarification?tr("I could not confirm the details. Your original appointment is unchanged. A human can review it.","विवरण की पुष्टि नहीं हुई। पुरानी बुकिंग नहीं बदली है। मानव विशेषज्ञ समीक्षा कर सकते हैं।"):reply;
      append("agent",finalMessage);
      const friendlyTime=slot=>{
        if(!slot)return "";
        const [hour,min]=slot.split(":").map(Number);
        return (hour%12||12)+":"+String(min).padStart(2,"0")+" "+(hour<12?"AM":"PM");
      };
      const techName=id=>fixtures?.technicians?.find(t=>t.id===id)?.name??id;
      const success=["confirmed","rescheduled","cancelled"].includes(a.status);
      const assignment=a.assigned?'<strong class="result-time">'+escapeHtml(friendlyTime(a.assigned.slot))+'</strong><p class="result-meta">'+escapeHtml(techName(a.assigned.technician))+' · '+escapeHtml(a.assigned.technician)+'</p>':'<p>'+escapeHtml(a.reason)+'</p>';
      const wait=a.waitlist?'<div class="result-note"><strong>Waitlist offer</strong><span>'+escapeHtml(a.waitlist.customer+" · "+friendlyTime(a.waitlist.slot))+'</span></div>':"";
      const alternatives=a.alternatives?.length?'<div class="result-note"><strong>Available</strong><span>'+a.alternatives.map(x=>escapeHtml(friendlyTime(x.slot)+" / "+x.technician)).join(", ")+'</span></div>':"";
      v("voice-result").innerHTML='<div class="result '+(success?"success-result":"")+'"><div class="result-top">'+badge(a.status,kind(a.status))+(success?'<span class="result-icon" aria-label="Successful decision">✓</span>':"")+'</div>'+assignment+wait+alternatives+'</div>';
      v("voice-result").hidden=false;v("voice-inspection").hidden=false;v("voice-log").scrollTop=v("voice-log").scrollHeight;
      v("voice-json").textContent=JSON.stringify(a.details??{},null,2);v("voice-extract-mode").textContent=a.model??"not-used";
      v("voice-audit").innerHTML='<div class="auditrow"><b>Simulation run</b><p>'+escapeHtml(result.run_id)+'</p></div>'+a.events.map(e=>'<div class="auditrow"><b>'+escapeHtml(e.agent)+'</b><p>'+escapeHtml(e.message)+'</p></div>').join("")+(a.faq?'<div class="auditrow"><b>RAG: '+escapeHtml(a.faq.source??"No match")+'</b><p>'+escapeHtml(a.faq.answer)+'</p></div>':"")+Object.entries(result.stores??{}).map(([k,val])=>'<div class="store-row"><span>'+escapeHtml(k)+'</span>'+badge(val,val==="saved"?"good":"warn")+'</div>').join("");
      if(retry){
        // Previous raw answers travel with the next request; the backend retains only
        // supplied, non-conflicting fields. Ask about the missing field, not everything.
        v("voice-message").value="";
        v("voice-message").placeholder=s.missingTime?tr("4 PM","शाम चार बजे"):!a.details?.problem?tr("AC not cooling","पानी लीक"):tr("Nearby landmark","नज़दीकी लैंडमार्क");
        if(v("voice").classList.contains("active"))speak(reply,s.mode==="voice");
        else waitForInput();
      }else if(v("voice").classList.contains("active"))speak(finalMessage,false);else status("done","Simulation completed. Open the voice tab to review.");
    }catch(e){s.stage="ended";status("error","Request failed: "+e.message+". Review the server before starting again.");}
    finally{stateLock(false);controls()}
  }
  v("voice-start").onclick=()=>start("voice");v("voice-text-start").onclick=()=>start("text");
  v("voice-stop").onclick=()=>{if(session?.stage==="processing")return;stopAudio();session.stage="ended";status("idle","Session ended. No further audio is captured.")};
  v("voice-listen").onclick=listen;v("voice-send").onclick=()=>accept(v("voice-message").value);
  v("voice-message").addEventListener("keydown",e=>{if(e.key==="Enter"&&(e.ctrlKey||e.metaKey)){e.preventDefault();accept(v("voice-message").value)}});
  v("voice-replay").onclick=()=>{if(session?.lastReply)speak(session.lastReply,false,true)};
  v("voice-no-answer").onclick=()=>accept("",true);
  v("export-voice").onclick=()=>{if(session?.evidence&&typeof downloadEvidence==="function")downloadEvidence("nexgenvoice-voice-"+session.evidence.backend_result.run_id+".json",session.evidence)};
  document.querySelectorAll("[data-voice-time]").forEach(el=>el.onclick=()=>accept(el.dataset.voiceTime,false,"time_selection"));
  document.querySelectorAll("[data-voice-key]").forEach(el=>el.onclick=()=>accept(el.dataset.voiceKey==="none"?"":el.dataset.voiceKey,el.dataset.voiceKey==="none","keypad"));
  document.querySelectorAll("[data-tab],[data-go]").forEach(el=>el.addEventListener("click",()=>{
    if((el.dataset.tab||el.dataset.go)!=="voice"&&session&&session.stage!=="processing"){stopAudio();if(talkable())waitForInput("Audio paused. Return to resume your session.")}
  }));
  window.addEventListener("pagehide",stopAudio);
  function initialize(data){
    v("voice-visit").innerHTML=data.visits.map(x=>'<option value="'+escapeHtml(x.id)+'">'+escapeHtml(x.id+" · "+x.appliance+" · "+x.slot)+'</option>').join("");
    if(data.visits.some(x=>x.id==="V05"))v("voice-visit").value="V05";
    controls();
  }
  v("voice-capability").textContent="Browser speech: "+(canSpeak?"speaker available":"speaker unavailable")+" · "+(Recognition?"microphone recognition supported":"recognition unavailable")+". Availability depends on device and permissions.";
  document.addEventListener("nexgen:ready",e=>initialize(e.detail));if(fixtures)initialize(fixtures);
})();
