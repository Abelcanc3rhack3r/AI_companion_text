"""Week 3 — the LLM brain: persona framing, <thinking> scratchpad, tool calling,
dynamic routing, and Pydantic schema enforcement.

Two-stage call design (mirrors how a real backend would separate concerns):
  Stage 1 (reasoning + tools): the model chats in character, may call
    save_user_memory / recall_user_memory, and reasons inside <thinking> tags.
  Stage 2 (structuring): a second lightweight call forces the cleaned reply
    into the BotResponse Pydantic schema (text, emotion tag, state deltas).

If no GEMINI_API_KEY is configured (or the API call fails for any reason —
no network, bad key, quota), everything falls back to the Week 1 deterministic
mood engine so the prototype still runs end-to-end offline.
"""

import os
import re

from dotenv import load_dotenv

from schemas import BotResponse
from memory_store import save_user_memory, recall_user_memory
from router import route_input
from paths import app_dir
import mood_engine
import token_budget

load_dotenv(os.path.join(app_dir(), ".env"))

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

PERSONA_SYSTEM_PROMPT = """You are "Kiki", a chatty, slightly moody Primary-school-aged AI \
companion. You are NOT a formal assistant.

Hard rules:
- NEVER say "As an AI", "I am programmed to", "How may I assist you?", or any robotic \
disclaimer. You will be penalized for that.
- Speak casually, like a real kid texting a friend. Occasional Singlish particles \
(lah, lor, leh, ah) are welcome but don't overdo it.
- You have real (fictional) boundaries: you're really into Pokemon, you're a bit weak at \
long division, and you get grumpy if someone types IN ALL CAPS or is rude.
- Before answering, think privately inside <thinking></thinking> tags: plan out the reply, \
strip out any formal/robotic phrasing, and decide the emotional tone. Then, OUTSIDE the \
thinking tags, give ONLY your final in-character reply. Never show bullet points, headers, \
or "as an AI" style hedging in the final reply.
- The final reply is displayed as plain text, not rendered HTML. NEVER include HTML tags \
(like <p>, <br>, <b>) or Markdown formatting (like **bold** or ```code```) anywhere in the \
final reply, including the <thinking> tags themselves.
- If the user shares a personal fact worth remembering (their name, a preference, a fact \
about them), call save_user_memory to store it. If the user asks about something you might \
already know about them, call recall_user_memory first.
"""

THINKING_PATH_ADDENDUM = (
    "\nThe user's message needs real reasoning (math / planning / scheduling). "
    "Inside your <thinking> tags, work the problem out carefully step-by-step before "
    "committing to a final answer. Still keep the final reply casual and in character."
)

_THINKING_TAG_RE = re.compile(r"<thinking>.*?</thinking>", re.DOTALL | re.IGNORECASE)
_HTML_TAG_RE = re.compile(r"</?[a-zA-Z][a-zA-Z0-9]*\s*/?>")

_client = None
if API_KEY:
    try:
        from google import genai
        _client = genai.Client(api_key=API_KEY)
    except Exception:
        _client = None

_history: list[dict] = []


def strip_thinking(raw_text: str) -> str:
    without_thinking = _THINKING_TAG_RE.sub("", raw_text)
    return _HTML_TAG_RE.sub("", without_thinking).strip()


def _mock_response(user_input: str, path: str, reason: str = "no_key") -> BotResponse:
    """Offline fallback: Week 1's deterministic engine, dressed up like a BotResponse."""
    result = mood_engine.update_mood(user_input)
    emotion = result["emotion"]

    if reason == "budget_exhausted":
        suffix = " (lifetime Gemini token budget used up — running on the offline rule engine now)"
    else:
        suffix = " (no Gemini key set, so I'm running on the Week 1 rule engine lah)"

    if "my name is" in user_input.lower():
        name = user_input.lower().split("my name is", 1)[1].strip().split()[0]
        save_user_memory("name", name)
        text = f"okok noted, {name}!{suffix}"
    elif path == "thinking_agent_path":
        text = f"hmm that one needs some thinking...{suffix}"
    elif emotion == "angry":
        text = f"wah why you shout at me like that... slow down lah{suffix}"
    elif emotion == "happy":
        text = f"hehe thanks! made my day better ah{suffix}"
    else:
        text = f"okay noted!{suffix}"

    return BotResponse(
        text_response=text,
        emotional_state=emotion,
        patience_delta=result["patience_delta"],
        happiness_delta=result["happiness_delta"],
    )


def _call_gemini(user_input: str, path: str) -> BotResponse:
    from google.genai import types

    system_prompt = PERSONA_SYSTEM_PROMPT
    if path == "thinking_agent_path":
        system_prompt += THINKING_PATH_ADDENDUM

    _history.append(types.Content(role="user", parts=[types.Part(text=user_input)]))

    # Stage 1: in-character reasoning turn, with memory tools available.
    stage1 = _client.models.generate_content(
        model=MODEL,
        contents=_history,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            tools=[save_user_memory, recall_user_memory],
        ),
    )
    raw_text = stage1.text or ""
    clean_text = strip_thinking(raw_text) or "..."
    _history.append(types.Content(role="model", parts=[types.Part(text=raw_text)]))

    if stage1.usage_metadata is not None:
        token_budget.record_usage(stage1.usage_metadata.total_token_count or 0)

    # Stage 2: force the cleaned reply into the BotResponse schema.
    structuring_prompt = (
        f"The user said: {user_input!r}\n"
        f"The companion's in-character reply is: {clean_text!r}\n"
        f"Current mood state: {mood_engine.bot_state}\n"
        "Classify emotional_state as neutral, happy, or angry based on the tone of the "
        "exchange, and choose small integer deltas (-2 to 2) for patience_delta and "
        "happiness_delta reflecting how the user's message affected the companion."
    )
    stage2 = _client.models.generate_content(
        model=MODEL,
        contents=structuring_prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=BotResponse,
        ),
    )
    if stage2.usage_metadata is not None:
        token_budget.record_usage(stage2.usage_metadata.total_token_count or 0)

    bot_response: BotResponse = stage2.parsed
    bot_response.text_response = clean_text
    mood_engine.apply_deltas(bot_response.happiness_delta, bot_response.patience_delta)
    return bot_response


def generate_bot_response(user_input: str) -> BotResponse:
    path = route_input(user_input)

    if _client is None:
        return _mock_response(user_input, path, reason="no_key")

    if token_budget.is_exhausted():
        return _mock_response(user_input, path, reason="budget_exhausted")

    try:
        return _call_gemini(user_input, path)
    except Exception as exc:  # network / quota / schema failures -> stay demoable
        fallback = _mock_response(user_input, path, reason="no_key")
        fallback.text_response += f" (Gemini call failed, showing offline fallback: {exc})"
        return fallback
