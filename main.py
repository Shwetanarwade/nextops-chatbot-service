"""Chatbot service: receives a question from the dashboard and returns the answer."""
import urllib.error
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

import brain

app = FastAPI(title="NextOps Chatbot Service")


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=5000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=500, pattern=r"\S")
    history: list[Message] = Field(default=[], max_length=6)


@app.get("/health")
def health():
    return {"status": "UP", "mode": brain.MODE}


@app.post("/chat")
def chat(request: ChatRequest):
    history = [m.model_dump() for m in request.history]
    # The model needs question, answer, question, answer...
    if [m["role"] for m in history] != ["user", "assistant"] * (len(history) // 2):
        raise HTTPException(422, "History must be pairs of question and answer.")
    try:
        answer, notes, tools = brain.answer(request.message, history)
    except urllib.error.URLError as error:
        print("query-service failed:", error)
        raise HTTPException(502, "Could not read the live plant data. Please try again.")
    except Exception as error:
        print("Answer failed:", type(error).__name__, error)
        if getattr(error, "status", None) == 429:
            raise HTTPException(503, "The Bedrock limit is reached. Please try again later.")
        raise HTTPException(502, "The chatbot could not answer. Please try again.")
    return {"answer": answer, "notes": notes, "tools": tools, "mode": brain.MODE}
