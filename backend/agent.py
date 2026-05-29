"""
AI Personal Assistant Agent
Core agent logic using tool-calling patterns (LangChain-style ReAct agent)
"""

import json
import datetime
from anthropic import Anthropic

client = Anthropic()

# ---------------------------------------------------------------------------
# Tool definitions (schemas passed to the model)
# ---------------------------------------------------------------------------

TOOLS = [
    {
        "name": "add_task",
        "description": "Add a new task or to-do item for the user.",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Task title"},
                "priority": {
                    "type": "string",
                    "enum": ["low", "medium", "high"],
                    "description": "Task priority level",
                },
                "due_date": {
                    "type": "string",
                    "description": "Due date in YYYY-MM-DD format (optional)",
                },
            },
            "required": ["title", "priority"],
        },
    },
    {
        "name": "list_tasks",
        "description": "List all current tasks, optionally filtered by priority or status.",
        "input_schema": {
            "type": "object",
            "properties": {
                "filter_priority": {
                    "type": "string",
                    "enum": ["low", "medium", "high", "all"],
                    "description": "Filter tasks by priority",
                },
                "show_completed": {
                    "type": "boolean",
                    "description": "Whether to include completed tasks",
                },
            },
        },
    },
    {
        "name": "complete_task",
        "description": "Mark a task as completed by its ID.",
        "input_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "integer", "description": "The ID of the task to complete"},
            },
            "required": ["task_id"],
        },
    },
    {
        "name": "add_reminder",
        "description": "Set a reminder for the user at a specific date and time.",
        "input_schema": {
            "type": "object",
            "properties": {
                "message": {"type": "string", "description": "Reminder message"},
                "remind_at": {
                    "type": "string",
                    "description": "ISO datetime string, e.g. 2024-12-25T09:00:00",
                },
            },
            "required": ["message", "remind_at"],
        },
    },
    {
        "name": "list_reminders",
        "description": "List all upcoming reminders.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "get_datetime",
        "description": "Get the current date and time.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "answer_question",
        "description": (
            "Answer a general knowledge question or provide information on a topic. "
            "Use this when the user asks something that does not require task/reminder management."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "question": {"type": "string", "description": "The question to answer"},
            },
            "required": ["question"],
        },
    },
]

# ---------------------------------------------------------------------------
# In-memory storage (replace with a real DB for production)
# ---------------------------------------------------------------------------

_tasks: list[dict] = []
_reminders: list[dict] = []
_task_counter = 0


def _next_task_id() -> int:
    global _task_counter
    _task_counter += 1
    return _task_counter


# ---------------------------------------------------------------------------
# Tool implementations
# ---------------------------------------------------------------------------

def tool_add_task(title: str, priority: str, due_date: str = None) -> dict:
    task = {
        "id": _next_task_id(),
        "title": title,
        "priority": priority,
        "due_date": due_date,
        "completed": False,
        "created_at": datetime.datetime.now().isoformat(),
    }
    _tasks.append(task)
    return {"status": "success", "task": task}


def tool_list_tasks(filter_priority: str = "all", show_completed: bool = False) -> dict:
    result = [
        t for t in _tasks
        if (filter_priority == "all" or t["priority"] == filter_priority)
        and (show_completed or not t["completed"])
    ]
    return {"tasks": result, "count": len(result)}


def tool_complete_task(task_id: int) -> dict:
    for task in _tasks:
        if task["id"] == task_id:
            task["completed"] = True
            return {"status": "success", "task": task}
    return {"status": "error", "message": f"Task with ID {task_id} not found"}


def tool_add_reminder(message: str, remind_at: str) -> dict:
    reminder = {
        "id": len(_reminders) + 1,
        "message": message,
        "remind_at": remind_at,
        "created_at": datetime.datetime.now().isoformat(),
    }
    _reminders.append(reminder)
    return {"status": "success", "reminder": reminder}


def tool_list_reminders() -> dict:
    upcoming = sorted(_reminders, key=lambda r: r["remind_at"])
    return {"reminders": upcoming, "count": len(upcoming)}


def tool_get_datetime() -> dict:
    now = datetime.datetime.now()
    return {
        "datetime": now.isoformat(),
        "date": now.strftime("%A, %B %d %Y"),
        "time": now.strftime("%I:%M %p"),
    }


def tool_answer_question(question: str) -> dict:
    """
    For demo purposes this delegates back to the LLM without tools.
    In production you could add a RAG pipeline or web search here.
    """
    resp = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=512,
        system="You are a knowledgeable assistant. Answer concisely and helpfully.",
        messages=[{"role": "user", "content": question}],
    )
    return {"answer": resp.content[0].text}


# ---------------------------------------------------------------------------
# Tool dispatcher
# ---------------------------------------------------------------------------

TOOL_MAP = {
    "add_task": tool_add_task,
    "list_tasks": tool_list_tasks,
    "complete_task": tool_complete_task,
    "add_reminder": tool_add_reminder,
    "list_reminders": tool_list_reminders,
    "get_datetime": tool_get_datetime,
    "answer_question": tool_answer_question,
}


def execute_tool(name: str, inputs: dict) -> str:
    if name not in TOOL_MAP:
        return json.dumps({"error": f"Unknown tool: {name}"})
    result = TOOL_MAP[name](**inputs)
    return json.dumps(result, default=str)


# ---------------------------------------------------------------------------
# Agent loop
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are Aria, a professional and friendly AI personal assistant.
You help users manage tasks, set reminders, answer questions, and stay organised.

Guidelines:
- Always use the appropriate tool to fulfill a request.
- Be concise but warm in your responses.
- When listing tasks or reminders, format them in a clear, readable way.
- If a user's intent is ambiguous, ask a clarifying question.
- Today's context (date/time) can be fetched with the get_datetime tool.
"""


def run_agent(user_message: str, conversation_history: list[dict]) -> tuple[str, list[dict]]:
    """
    Run one turn of the agent loop.
    Returns the assistant's final text response and the updated history.
    """
    history = conversation_history + [{"role": "user", "content": user_message}]

    while True:
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=history,
        )

        # Append assistant turn to history
        history.append({"role": "assistant", "content": response.content})

        # If model wants to use a tool
        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result = execute_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                    })
            # Feed tool results back
            history.append({"role": "user", "content": tool_results})
            continue  # Next iteration: model processes tool results

        # Model is done — extract final text
        final_text = ""
        for block in response.content:
            if hasattr(block, "text"):
                final_text += block.text

        return final_text, history


# ---------------------------------------------------------------------------
# CLI runner (for quick testing without the web UI)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("Aria – AI Personal Assistant  (type 'exit' to quit)\n")
    history = []
    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in ("exit", "quit"):
            break
        if not user_input:
            continue
        reply, history = run_agent(user_input, history)
        print(f"\nAria: {reply}\n")
