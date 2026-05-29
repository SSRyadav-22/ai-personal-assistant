# 🤖 Aria – AI Personal Assistant Agent

A full-stack AI agent that manages tasks, sets reminders, and answers questions using **tool-calling** (function calling) with the Anthropic API. Built with Python, FastAPI, and a clean browser-based UI.

---

## ✨ Features

| Capability | Description |
|---|---|
| 🗂️ **Task Management** | Add, list, filter, and complete tasks by priority |
| ⏰ **Reminders** | Set and retrieve date-time reminders |
| 💬 **Q&A** | General knowledge answers via LLM |
| 🔁 **Multi-turn Memory** | Full conversation history per session |
| 🛠️ **Tool-Calling Agent** | ReAct-style agent loop with 7 tools |
| 🌐 **REST API** | FastAPI backend with clean endpoints |
| 🖥️ **Web UI** | Minimal, professional chat interface |

---

## 🏗️ Architecture

```
User Message
     │
     ▼
 FastAPI Server  ←──────────────────────────────┐
     │                                           │
     ▼                                           │
  Agent Loop (agent.py)                          │
     │                                           │
     ├─→ Anthropic API (claude-sonnet-4)         │
     │        │                                  │
     │   stop_reason == "tool_use"               │
     │        │                                  │
     ▼        ▼                                  │
  Tool Dispatcher                                │
  ┌─────────────────────────────┐                │
  │ add_task / list_tasks       │                │
  │ complete_task               │──→ Result ─────┘
  │ add_reminder / list_reminders│
  │ get_datetime                │
  │ answer_question             │
  └─────────────────────────────┘
     │
     ▼
  Final Text Response → User
```

**Key Pattern**: The agent uses a **ReAct loop** — the model reasons, calls a tool, observes the result, and continues until it produces a final text response. This is the foundation of all modern AI agents.

---

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- Anthropic API key → [console.anthropic.com](https://console.anthropic.com)

### 1. Clone and install

```bash
git clone https://github.com/YOUR_USERNAME/ai-personal-assistant.git
cd ai-personal-assistant

pip install -r requirements.txt
```

### 2. Set your API key

```bash
export ANTHROPIC_API_KEY="sk-ant-..."
# Windows: set ANTHROPIC_API_KEY=sk-ant-...
```

### 3. Run the backend

```bash
uvicorn backend.server:app --reload
# → Running on http://localhost:8000
```

### 4. Open the UI

Open `frontend/index.html` in your browser.  
Or serve it: `python -m http.server 3000 --directory frontend`

### 5. Try it out!

- *"Add a high priority task: finish the project report"*
- *"Remind me to check emails at 9am tomorrow"*
- *"What tasks do I have?"*
- *"Explain transformers in simple terms"*

---

## 🛠️ Available Agent Tools

| Tool | Description |
|---|---|
| `add_task` | Create a task with title, priority (low/medium/high), optional due date |
| `list_tasks` | List tasks, filterable by priority and completion status |
| `complete_task` | Mark a task as done by ID |
| `add_reminder` | Set a reminder with a message and datetime |
| `list_reminders` | Retrieve all upcoming reminders |
| `get_datetime` | Get current date and time |
| `answer_question` | Answer general knowledge questions |

---

## 🌐 REST API Reference

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/chat` | Send a message to the agent |
| `DELETE` | `/session/{id}` | Clear conversation history |
| `GET` | `/tasks` | Fetch all tasks |
| `GET` | `/reminders` | Fetch all reminders |

**Example chat request:**
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"session_id": "my-session", "message": "Add a task: review the PR"}'
```

---

## 🧪 Running Tests

```bash
pytest tests/ -v
```

---

## 📁 Project Structure

```
ai-personal-assistant/
├── backend/
│   ├── agent.py          # Core agent logic + tool implementations
│   └── server.py         # FastAPI REST API server
├── frontend/
│   └── index.html        # Single-page chat UI
├── tests/
│   └── test_agent.py     # Unit tests for all tools
├── requirements.txt
└── README.md
```

---

## 🔧 Tech Stack

| Layer | Technology |
|---|---|
| LLM | Anthropic Claude (claude-sonnet-4) |
| Agent Pattern | Tool-calling / ReAct loop |
| Backend | Python, FastAPI, Uvicorn |
| Frontend | Vanilla HTML/CSS/JS |
| Testing | pytest |

**Good-to-have integrations (extend this project):**
- `LangChain` — for chain composition and memory abstraction
- `MongoDB` / `PostgreSQL` — persistent task/reminder storage
- `Hugging Face` — swap in open-source LLMs
- `AWS Lambda` — serverless deployment
- `OpenAI API` — alternative LLM provider

---

## 💡 How It Works — The Agent Loop

```python
while True:
    response = anthropic.messages.create(
        model="claude-sonnet-4",
        tools=TOOLS,           # Tool schemas
        messages=history       # Full conversation history
    )

    if response.stop_reason == "tool_use":
        # Execute the tool and feed result back
        result = execute_tool(tool_name, tool_inputs)
        history.append(tool_result)
        continue               # Model continues reasoning

    # Model is done — return final text
    return response.text
```

The model decides **which tool to call**, **when to call it**, and **how to interpret the result** — that's what makes it an *agent* rather than a simple chatbot.

---

## 📄 License

MIT — free to use and extend.
