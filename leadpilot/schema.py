from typing import Literal
from pydantic import BaseModel, Field, ConfigDict
class Qualification(BaseModel):
    model_config = ConfigDict(extra="forbid")
    need: str | None = None
    budget: str | None = None
    timeline: str | None = None
    decision_maker: bool | None = None
    company: str | None = None
    location: str | None = None
    intent: Literal["business","browsing","out_of_scope","unknown"] = "unknown"
    language: str = "en"
    confidence: float = Field(default=0.5,ge=0,le=1)
class Contact(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    handle: str | None = None
class Event(BaseModel):
    event_id: str = Field(min_length=1,max_length=180)
    source: Literal["instagram","website"]
    contact: Contact
    message: str = Field(min_length=1,max_length=6000)
