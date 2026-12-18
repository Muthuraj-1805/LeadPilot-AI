from typing import Literal
from pydantic import BaseModel, Field, ConfigDict, StringConstraints
from typing import Annotated

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=180)]
Message = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=6000)]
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
    event_id: Text
    source: Literal["instagram","website"]
    contact: Contact
    message: Message


class WebsiteWebhook(Contact):
    submission_id: Text
    message: Message


class InstagramSender(Contact):
    username: str | None = None


class InstagramMessage(BaseModel):
    text: Message


class InstagramWebhook(BaseModel):
    event_id: Text
    sender: InstagramSender = Field(default_factory=InstagramSender)
    message: Message | InstagramMessage
