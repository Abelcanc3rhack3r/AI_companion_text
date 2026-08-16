"""Week 2 — FastAPI server exposing the bot brain over HTTP.

Client-server split: this file is the "server" half. The "client" half lives
in static/app.js and only ever talks to this process through the /chat and
/state JSON endpoints — it never imports Python directly.
"""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from gemini_client import generate_bot_response, API_KEY
from paths import resource_dir
import mood_engine
import memory_store
import token_budget

STATIC_DIR = os.path.join(resource_dir(), "static")

app = FastAPI(title="AI Companion — Week 2/3 Prototype")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    user_input: str


@app.post("/chat")
def chat(request: ChatRequest):
    bot_response = generate_bot_response(request.user_input)
    return {
        "reply": bot_response.text_response,
        "emotion": bot_response.emotional_state,
        "patience_delta": bot_response.patience_delta,
        "happiness_delta": bot_response.happiness_delta,
        "bot_state": mood_engine.bot_state,
    }


@app.get("/state")
def state():
    return {
        "bot_state": mood_engine.bot_state,
        "memory": memory_store.all_memory(),
        "gemini_connected": API_KEY is not None and not token_budget.is_exhausted(),
        "tokens_used": token_budget.tokens_used(),
        "tokens_remaining": token_budget.tokens_remaining(),
        "token_limit": token_budget.TOKEN_LIMIT,
        "budget_exhausted": token_budget.is_exhausted(),
    }


app.mount("/images", StaticFiles(directory=os.path.join(STATIC_DIR, "images")), name="images")
app.mount("/assets", StaticFiles(directory=STATIC_DIR), name="assets")


@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))
