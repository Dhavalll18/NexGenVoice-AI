/* Pure menu interpretation, shared by browser and Node regression tests. */
(function (root) {
 "use strict";
 const DIGITS="०१२३४५६७८९";
 const normalize=(value)=>String(value??"").normalize("NFKC").replace(/[०-९]/g,c=>String(DIGITS.indexOf(c))).toLowerCase().trim().replace(/[.!?,।]+$/u,"").replace(/\s+/g," ");
 const numberWords={zero:"0",one:"1",two:"2",three:"3",four:"4",five:"5",six:"6",seven:"7",eight:"8",nine:"9","शून्य":"0","एक":"1","दो":"2","तीन":"3","चार":"4","पाँच":"5","पांच":"5","छह":"6","सात":"7","आठ":"8","नौ":"9"};
 const commands={
  "1":/^(?:confirm|confirm appointment|confirm visit|confirm my visit|yes confirm|i confirm|i want to confirm|पुष्टि|पुष्टि करें|कन्फर्म|कन्फर्म करो|हां पुष्टि|हाँ पुष्टि|haan confirm)$/u,
  "2":/^(?:cancel|cancel appointment|cancel visit|cancel my visit|i want to cancel|रद्द|रद्द करें|रद्द करो|कैंसल|कैंसिल|cancel karo)$/u,
  "3":/^(?:reschedule|reschedule appointment|reschedule visit|reschedule my visit|reschedule my appointment|i want to reschedule|i would like to reschedule|please reschedule|change time|change slot|change my appointment|change my visit|समय बदलें|समय बदलो|रिशेड्यूल|दूसरा समय|time badlo)$/u
 };
 function parseMenu(value){
  const raw=String(value??"").trim().slice(0,2000);const s=normalize(raw);
  if(!s) return {key:null,utterance:"",choice_transcript:null};
  const choice=s.replace(/^(?:please\s+)?(?:press|option|number|key|say|दबाएँ|दबाएं)\s+/u,"").replace(/\s+(?:please|दबाएँ|दबाएं|दबाओ|नंबर)$/u,"");
  if(/^[0-9]$/.test(choice)||Object.prototype.hasOwnProperty.call(numberWords,choice)) return {key:numberWords[choice]??choice,utterance:"",choice_transcript:raw};
  // Android may return repeated final words as a single transcript.
  // Only accept repeated, identical explicit numbers (never mixed choices).
  const tokens=choice.replace(/[,!.]+/gu," ").trim().split(/\s+/u);
  const digits=tokens.map(x=>/^[0-9]$/.test(x)?x:numberWords[x]);
  if(digits.length>1&&digits.every(x=>x&&x===digits[0]))
    return {key:digits[0],utterance:"",choice_transcript:raw};

  // Safety and opt-out take precedence over an unrelated menu command.
  if(/do not call|don't call|stop calling|never call|कॉल मत|फोन मत|दोबारा मत|call mat|burning smell|smoke|sparks|जलने|धुआ|चिंगारी/u.test(s)) return {key:"voice",utterance:raw,choice_transcript:raw};
  for(const [key,pattern] of Object.entries(commands)) if(pattern.test(s)) return {key,utterance:"",choice_transcript:raw};
  if(/^(?:i (?:will not|won't) be home|i (?:am not|won't be) at home|कल मैं घर पर नहीं रहूंगा|कल मैं घर पर नहीं रहूँगा)$/u.test(s)) return {key:"2",utterance:raw,choice_transcript:raw};
  // Never guess a booking mutation from ambiguous language.
  return {key:"unrecognized",utterance:"",choice_transcript:raw};
 }
 const prompts={en:{menu:"Say one to confirm, two to cancel, or three to reschedule tomorrow’s visit.",details:"Please tell me the appliance issue, a nearby landmark, and your preferred time: 9 AM, 10 AM, 2 PM or 4 PM.",detailPlaceholder:"Problem: AC not cooling; landmark: library; 4 PM"},hi:{menu:"कल की विज़िट की पुष्टि के लिए एक बोलें, रद्द करने के लिए दो, और समय बदलने के लिए तीन बोलें।",details:"कृपया उपकरण की समस्या, नज़दीकी लैंडमार्क और अपना पसंदीदा समय बताएं: सुबह नौ, सुबह दस, दोपहर दो या शाम चार बजे।",detailPlaceholder:"समस्या: पानी लीक; लैंडमार्क: पार्क; 2 बजे"}};
 const api={normalize,parseMenu,prompts};
 if(typeof module!=="undefined"&&module.exports)module.exports=api;else root.NexGenVoiceCore=api;
})(typeof globalThis!=="undefined"?globalThis:this);
