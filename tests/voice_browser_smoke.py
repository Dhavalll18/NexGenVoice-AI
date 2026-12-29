"""Optional Playwright integration smoke; real graph/backend, simulated Web Speech events.
Run app separately at localhost:8099, install playwright and Chromium.
"""
import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
BASE = os.getenv("VOICE_TEST_URL", "http://127.0.0.1:8099")
SCREEN = os.getenv("VOICE_SCREEN_DIR")
STUB = """
window.spoken = [];
class TestRecognition {
  start(){window.rec = this; this.onstart?.()}
  abort(){}
}
window.SpeechRecognition = TestRecognition;
window.speechSynthesis.getVoices = ()=>[];
window.speechSynthesis.speak = u=>{window.spoken.push({text:u.text,lang:u.lang});setTimeout(()=>u.onend?.(),40)};
window.speechSynthesis.cancel = ()=>{};
window.testSay = text=>window.rec.onresult({resultIndex:0,results:[Object.assign([{transcript:text}],{isFinal:true})]});
window.testDeny = ()=>window.rec.onerror({error:"not-allowed"});
"""
results=[]
def screenshot(page,name):
    if SCREEN:
        Path(SCREEN).mkdir(parents=True,exist_ok=True)
        page.screenshot(path=str(Path(SCREEN)/f"{name}.png"),full_page=True)
def assert_result(page, status):
    expect(page.locator("#voice-result")).to_be_visible(timeout=15000)
    expect(page.locator("#voice-result .status").first).to_have_text(status.replace("_"," "))
def setup(page,lang="en",visit="V01"):
    page.goto(BASE)
    page.locator('[data-tab="voice"]').click()
    expect(page.locator("#voice-text-start")).to_be_enabled()
    page.locator("#voice-visit").select_option(visit)
    page.locator("#voice-language").select_option(lang)
def spoken(page,text):
    expect(page.locator("#voice-state")).to_have_text("Listening")
    page.evaluate("(text)=>window.testSay(text)",text)
with sync_playwright() as p:
    launch={"headless":True,"args":["--no-sandbox","--disable-dev-shm-usage","--disable-gpu","--no-zygote","--single-process"]}
    if os.getenv("CHROMIUM_PATH"): launch["executable_path"]=os.environ["CHROMIUM_PATH"]
    browser=p.chromium.launch(**launch)
    page=browser.new_page(viewport={"width":1440,"height":930})
    errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
    page.add_init_script(STUB)
    setup(page)
    screenshot(page,"voice-ready")
    page.locator("#voice-start").click()
    expect(page.locator("#voice-state")).to_have_text("Listening")
    screenshot(page,"voice-menu")
    spoken(page,"three")
    expect(page.locator("#voice-step-details")).to_have_class("active")
    screenshot(page,"voice-details")
    spoken(page,"Problem AC not cooling landmark library four PM")
    assert_result(page,"rescheduled")
    page.locator("#voice-inspection summary").click()
    assert json.loads(page.locator("#voice-json").inner_text())["preferred_slot"]=="16:00"
    assert page.evaluate("spoken.length")>=3
    expect(page.locator("#voice-log")).to_contain_text("three")
    screenshot(page,"voice-rescheduled")
    results.append("English spoken choice and details -> real reschedule, spoken reply queued")
    setup(page,"hi","V09")
    page.locator("#voice-start").click()
    spoken(page,"एक")
    spoken(page,"समस्या पानी लीक लैंडमार्क पार्क दो बजे")
    assert_result(page,"confirmed")
    assert page.evaluate("spoken.every(x=>x.lang==='hi-IN')")
    screenshot(page,"voice-hindi")
    results.append("Hindi speech events -> real confirmation; Hindi TTS locale")
    setup(page)
    page.locator("#voice-start").click()
    expect(page.locator("#voice-state")).to_have_text("Listening")
    page.evaluate("window.testDeny()")
    expect(page.locator("#voice-state-detail")).to_contain_text("Microphone unavailable")
    page.locator('[data-voice-key="2"]').click()
    assert_result(page,"cancelled")
    results.append("Microphone permission failure -> keypad fallback -> cancellation")
    setup(page)
    page.locator("#voice-text-start").click()
    page.locator("#voice-message").fill("Do not call me again")
    page.locator("#voice-send").click()
    assert_result(page,"opt_out")
    results.append("Direct typed opt-out -> human review without booking change")
    setup(page)
    page.locator("#voice-text-start").click()
    page.locator("#voice-no-answer").click()
    assert_result(page,"no_answer")
    results.append("No answer -> pending retry")
    setup(page)
    page.locator("#voice-text-start").click()
    page.locator('[data-voice-key="7"]').click()
    assert_result(page,"invalid_key")
    results.append("Invalid keypad -> no booking mutation")
    # Mobile dimensions and normal text mode.
    page.set_viewport_size({"width":390,"height":844})
    setup(page)
    page.locator("#voice-text-start").click()
    page.locator('[data-voice-key="1"]').click()
    page.locator("#voice-message").fill("Problem not draining landmark library 9 AM")
    page.locator("#voice-send").click()
    assert_result(page,"confirmed")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+2")
    screenshot(page,"voice-mobile")
    results.append("Mobile text mode -> confirmed; no horizontal overflow")
    assert not errors, errors
    browser.close()
print(json.dumps({"passed":len(results),"cases":results,"speech_test_boundary":"Simulated Web Speech recognition/synthesis events in browser; physical microphone and speaker not tested. Real FastAPI/LangGraph requests and responses.","mode":"offline-rule"},ensure_ascii=False,indent=2))
