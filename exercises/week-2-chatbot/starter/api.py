"""Week 2: put your chatbot behind an HTTP API with FastAPI.

Run it (from the repo root):

    .venv/bin/python -m uvicorn api:app --app-dir exercises/week-2-chatbot/starter --reload
    # PowerShell:
    .venv\\Scripts\\python -m uvicorn api:app --app-dir exercises\\week-2-chatbot\\starter --reload

then open http://127.0.0.1:8000/docs. The routes are thin: all the logic is in chatbot.py.

Routes use plain `def`, not `async def`: llm.chat blocks while it waits for the model, and
FastAPI runs plain `def` routes in a thread pool so one slow reply can't freeze the server.
"""

from __future__ import annotations

import chatbot  # noqa: F401  (your chatbot.py, next to this file)
from fastapi import FastAPI, HTTPException, Response  # noqa: F401  (you'll use these)
from fastapi.responses import StreamingResponse  # noqa: F401
from pydantic import BaseModel, ConfigDict, Field  # noqa: F401

app = FastAPI(title="Octech Help chatbot (week 2)")


class ChatRequest(BaseModel):
    """Body of POST /chat and POST /chat/stream."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    session_id: str | None = None
    message: str = Field(min_length=1, max_length=chatbot.MAX_MESSAGE_CHARS)


class ChatResponse(BaseModel):
    """Body returned by POST /chat."""

    session_id: str
    reply: str


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    """Answer one message."""

    session_id = request.session_id if request.session_id is not None else chatbot.new_session()

    try:
        answer = chatbot.reply(session_id, request.message)
    except chatbot.UnknownSessionError:
        raise HTTPException(status_code=404, detail="Session not found.") from None
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None

    return ChatResponse(session_id=session_id, reply=answer)


@app.post("/chat/stream")
def chat_stream(request: ChatRequest) -> StreamingResponse:
    """Answer one message as a stream of plain text."""

    session_id = request.session_id if request.session_id is not None else chatbot.new_session()

    try:
        pieces = chatbot.reply_stream(session_id, request.message)
    except chatbot.UnknownSessionError:
        raise HTTPException(status_code=404, detail="Session not found.") from None
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None

    return StreamingResponse(pieces, media_type="text/plain", headers={"X-Session-Id": session_id})


@app.delete("/chat/{session_id}", status_code=204)
def delete_chat(session_id: str) -> Response:
    """End a session."""

    try:
        chatbot.end_session(session_id)
    except chatbot.UnknownSessionError:
        raise HTTPException(status_code=404, detail="Session not found.") from None

    return Response(status_code=204)
