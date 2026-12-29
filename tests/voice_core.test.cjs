const test=require("node:test");
const assert=require("node:assert/strict");
const {parseMenu}=require("../web/voice-core.js");
for (const [spoken,key] of [["one","1"],["एक","1"],["Press 7","7"],["तीन","3"],["३","3"],["reschedule","3"],["cancel my visit","2"],["don't cancel","unrecognized"],["Do not call me again","voice"],["There is a burning smell","voice"],["",null],["maybe cancel","unrecognized"],["three three three","3"],["3, 3","3"],["three two","unrecognized"],["I want to reschedule","3"],["three please","3"],["please say three","3"],["I would like to reschedule","3"],["not three","unrecognized"]]){
  test("spoken menu: "+JSON.stringify(spoken),()=>{
    const result=parseMenu(spoken);assert.equal(result.key,key);
    if(spoken)assert.equal(result.choice_transcript,spoken);
  });
}
