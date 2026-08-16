"""Week 1 — the deterministic mood engine, reused as Week 2/3's state container.

bot_state is the single source of truth for the companion's emotional numbers.
Week 3's LLM path doesn't replace this dict, it just supplies the deltas that
mutate it (patience_delta / happiness_delta from the Pydantic BotResponse).
"""

bot_state = {"happiness": 5, "patience": 5}

HAPPY_WORDS = ("thanks", "thank you", "good", "great", "awesome", "love", "nice")
ANGRY_TRIGGERS = ("!", "angry", "stupid", "hate")


def clamp(value: int, low: int = 0, high: int = 10) -> int:
    return max(low, min(high, value))


def apply_deltas(happiness_delta: int = 0, patience_delta: int = 0) -> dict:
    """Mutate bot_state in place and return it (used by both Week 1 fallback and Week 3 LLM path)."""
    bot_state["happiness"] = clamp(bot_state["happiness"] + happiness_delta)
    bot_state["patience"] = clamp(bot_state["patience"] + patience_delta)
    return bot_state


def update_mood(user_input: str) -> dict:
    """Deterministic Week 1 rule engine — used as the offline fallback when no
    Gemini API key is configured, so the prototype still runs end-to-end.
    """
    text = user_input.lower().strip()

    happiness_delta = 1 if any(w in text for w in HAPPY_WORDS) else 0
    patience_delta = -1 if any(t in text for t in ANGRY_TRIGGERS) else 0
    if text.isupper() and len(text) > 3:
        patience_delta -= 1

    apply_deltas(happiness_delta, patience_delta)

    if bot_state["patience"] <= 2:
        emotion = "angry"
    elif bot_state["happiness"] >= 7:
        emotion = "happy"
    else:
        emotion = "neutral"

    return {
        "emotion": emotion,
        "happiness_delta": happiness_delta,
        "patience_delta": patience_delta,
    }
