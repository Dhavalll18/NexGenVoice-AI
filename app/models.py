from __future__ import annotations
from typing import Literal, Annotated
from pydantic import BaseModel, Field

class Details(BaseModel):
    problem: str | None = None
    landmark: str | None = None
    preferred_slot: str | None = None
    intent: Literal["continue","cancel","reschedule","opt_out","unclear"] = "continue"
    urgent: bool = False
    question: str | None = None

class CallInput(BaseModel):
    visit_id: str = "V01"
    key: str | None = "1"
    utterance: str = Field(default="", max_length=2000)
    previous_utterances: list[Annotated[str, Field(max_length=2000)]] = Field(default_factory=list, max_length=2)
    language: Literal["en","hi"] = "en"
    followup_key: str | None = None
    choice_transcript: str | None = Field(default=None, max_length=2000)

class SimulationRequest(BaseModel):
    calls: list[CallInput] = Field(min_length=1,max_length=10)
