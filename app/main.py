"""The web server: sign in, ask by typing, ask by speaking."""

import asyncio
import base64
import logging
import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

import openai
from fastapi import Cookie, Depends, FastAPI, HTTPException, Response, UploadFile
from fastapi.staticfiles import StaticFiles
from itsdangerous import BadSignature, URLSafeTimedSerializer
from pydantic import BaseModel, Field

from app import agent, llm, rag, speech

log = logging.getLogger("uvicorn.error")

# Stands in for the company's real sign-in (Google, Microsoft or Okta). Pick a person and you are them.
PEOPLE = {p["id"]: p for p in (
    {"id": "E102", "name": "Rohan Mehta", "role": "Software Engineer"},
    {"id": "E103", "name": "Sana Qureshi", "role": "Support Lead"},
    {"id": "E104", "name": "Arjun Iyer", "role": "Engineering Manager"},
    {"id": "E101", "name": "Meera Nair", "role": "HR Manager"},
)}
EIGHT_HOURS = 8 * 60 * 60
MAX_AUDIO = 5_000_000

cookies = URLSafeTimedSerializer(os.environ["APP_SECRET"], salt="session")


@asynccontextmanager
async def start(_app: FastAPI):
    log.info("Loaded %s policy sections. Model: %s", await asyncio.to_thread(rag.load_policies), ", ".join(llm.MODELS))
    await asyncio.to_thread(speech.load)
    yield


app = FastAPI(title="Tidewell helpdesk", lifespan=start)


class SignIn(BaseModel):
    employee_id: str


class Question(BaseModel):
    text: str = Field(min_length=1, max_length=5000)


def session(helpdesk: str | None = Cookie(None)) -> dict:
    """Who is signed in, read from a signed cookie. A changed cookie does not pass."""
    try:
        return cookies.loads(helpdesk or "", max_age=EIGHT_HOURS)
    except BadSignature:
        raise HTTPException(401, "Please sign in first.") from None


async def reply_to(text: str, who: dict) -> dict:
    try:
        return await agent.answer(text, PEOPLE[who["id"]], who["thread"])
    except openai.OpenAIError as e:
        log.warning("Model call failed: %s", type(e).__name__)
        raise HTTPException(503, "The language model did not answer. Check the LLM settings in .env and try again.") from None


@app.get("/api/people")
def people():
    return list(PEOPLE.values())


@app.post("/api/signin")
def sign_in(body: SignIn, response: Response):
    if body.employee_id not in PEOPLE:
        raise HTTPException(404, "No such person.")
    # A new thread each time, so nobody inherits the last person's conversation.
    value = cookies.dumps({"id": body.employee_id, "thread": secrets.token_hex(8)})
    response.set_cookie("helpdesk", value, max_age=EIGHT_HOURS, httponly=True, samesite="strict")
    return PEOPLE[body.employee_id]


@app.post("/api/ask")
async def ask(body: Question, who: dict = Depends(session)):
    return await reply_to(body.text, who)


@app.post("/api/voice")
async def voice(audio: UploadFile, who: dict = Depends(session)):
    data = await audio.read(MAX_AUDIO + 1)
    if len(data) > MAX_AUDIO:
        raise HTTPException(413, "That recording is too long.")
    try:
        heard = await asyncio.to_thread(speech.listen, data)
    except Exception as e:      # the decoder has many error types for a broken file
        log.warning("Could not read a recording: %s", type(e).__name__)
        raise HTTPException(400, "That recording could not be read.") from None
    if not heard:
        raise HTTPException(422, "I didn't hear any words. Please try again.")
    reply = await reply_to(heard, who)      # the same path as a typed question, guardrails included
    sound = await asyncio.to_thread(speech.speak, reply["answer"])
    return {"heard": heard, **reply, "audio": base64.b64encode(sound).decode()}


@app.get("/api/health")
def health():
    return {"ok": True, "model": llm.MODELS[0]}


app.mount("/", StaticFiles(directory=Path(__file__).parent.parent / "web", html=True))
