"""Week 3 — Pydantic schema that forces the LLM into a deterministic output shape."""

from typing import Literal
from pydantic import BaseModel, Field


class BotResponse(BaseModel):
    """The one and only shape a bot reply is allowed to take.

    Backend/frontend code never parses free-form text — it reads these
    typed fields. That's the whole point of Week 3's schema-enforcement lesson.
    """

    text_response: str = Field(..., description="The human-facing reply text, persona-filtered.")
    emotional_state: Literal["neutral", "happy", "angry"] = Field(
        ..., description="Drives which avatar image the frontend swaps in."
    )
    patience_delta: int = Field(0, description="Amount to add to bot_state['patience'].")
    happiness_delta: int = Field(0, description="Amount to add to bot_state['happiness'].")
