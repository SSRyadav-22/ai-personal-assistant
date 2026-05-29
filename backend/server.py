"""
FastAPI server — exposes the agent over REST + SSE streaming
Run: uvicorn backend.server:app --reload
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import json
import asyncio

from agent import run_agent, tool_list_tasks, tool_list_reminders

app = FastAPI(title="AI Personal Assistant API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory session store (use Redis in production)
sessions: dict[str, list[dict]] = {}


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class ChatRequest(BaseModel):
    session_id: str
    message: str


class ChatResponse(BaseModel):
    session_id: str
    reply: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/")
def health():
    return {"status": "ok", "service": "AI Personal Assistant"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    """Single-turn chat endpoint."""
    history = sessions.get(req.session_id, [])
    reply, updated_history = run_agent(req.message, history)
    sessions[req.session_id] = updated_history
    return ChatResponse(session_id=req.session_id, reply=reply)


@app.delete("/session/{session_id}")
def clear_session(session_id: str):
    """Clear conversation history for a session."""
    sessions.pop(session_id, None)
    return {"status": "cleared", "session_id": session_id}


@app.get("/tasks")
def get_tasks(priority: str = "all", show_completed: bool = False):
    """Direct endpoint to retrieve current tasks."""
    return tool_list_tasks(filter_priority=priority, show_completed=show_completed)


@app.get("/reminders")
def get_reminders():
    """Direct endpoint to retrieve all reminders."""
    return tool_list_reminders()
