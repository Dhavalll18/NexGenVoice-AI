"""Verify real Gemini structured extraction through the LangGraph flow.

Uses synthetic data only. Never treats deterministic fallback as a live success.
"""
import os
from .engine import simulate
from .models import CallInput

def main():
    if not os.getenv("GOOGLE_API_KEY") or os.getenv("AI_MODE") != "gemini":
        raise SystemExit("Live verification requires GOOGLE_API_KEY and AI_MODE=gemini.")
    examples = [
        ("English", "V01", "en", "Problem: washing machine not draining; landmark: library; 9 AM", "09:00"),
        ("Hindi", "V10", "hi", "समस्या: एसी ठंडा नहीं कर रहा; लैंडमार्क: पार्क; शाम 4 बजे", "16:00"),
    ]
    for label, vid, lang, utterance, slot in examples:
        result = simulate([CallInput(visit_id=vid, key="1", language=lang, utterance=utterance)])["results"][0]
        if result["model"] != "gemini":
            raise SystemExit(f"{label}: live Gemini failed; fallback is not a pass.")
        extracted = result["details"]
        if not (extracted["problem"] and extracted["landmark"] and extracted["preferred_slot"] == slot
                and result["status"] == "confirmed"):
            raise SystemExit(f"{label}: unexpected structured extraction or decision.")
        print(f"{label}: real Gemini extraction and graph confirmation PASSED.")
    print("Verified 2/2 live bilingual cases.")

if __name__ == "__main__":
    main()
