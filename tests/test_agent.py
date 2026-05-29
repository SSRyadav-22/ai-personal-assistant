"""
Unit tests for AI Personal Assistant Agent tools
Run: pytest tests/test_agent.py -v
"""

import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

# Reset global state before importing
import backend.agent as agent_module


@pytest.fixture(autouse=True)
def reset_state():
    """Reset in-memory storage before each test."""
    agent_module._tasks.clear()
    agent_module._reminders.clear()
    agent_module._task_counter = 0
    yield


# ---------------------------------------------------------------------------
# Task tests
# ---------------------------------------------------------------------------

class TestAddTask:
    def test_add_basic_task(self):
        result = agent_module.tool_add_task("Write unit tests", "high")
        assert result["status"] == "success"
        assert result["task"]["title"] == "Write unit tests"
        assert result["task"]["priority"] == "high"
        assert result["task"]["completed"] is False

    def test_add_task_with_due_date(self):
        result = agent_module.tool_add_task("Submit report", "medium", "2024-12-31")
        assert result["task"]["due_date"] == "2024-12-31"

    def test_task_ids_increment(self):
        r1 = agent_module.tool_add_task("Task A", "low")
        r2 = agent_module.tool_add_task("Task B", "high")
        assert r2["task"]["id"] == r1["task"]["id"] + 1


class TestListTasks:
    def setup_method(self):
        agent_module.tool_add_task("High priority task", "high")
        agent_module.tool_add_task("Low priority task", "low")
        agent_module.tool_add_task("Another high task", "high")

    def test_list_all_tasks(self):
        result = agent_module.tool_list_tasks()
        assert result["count"] == 3

    def test_filter_by_priority(self):
        result = agent_module.tool_list_tasks(filter_priority="high")
        assert result["count"] == 2
        for task in result["tasks"]:
            assert task["priority"] == "high"

    def test_completed_tasks_hidden_by_default(self):
        tasks = agent_module.tool_list_tasks()["tasks"]
        agent_module.tool_complete_task(tasks[0]["id"])
        result = agent_module.tool_list_tasks()
        assert result["count"] == 2

    def test_show_completed_tasks(self):
        tasks = agent_module.tool_list_tasks()["tasks"]
        agent_module.tool_complete_task(tasks[0]["id"])
        result = agent_module.tool_list_tasks(show_completed=True)
        assert result["count"] == 3


class TestCompleteTask:
    def test_complete_existing_task(self):
        agent_module.tool_add_task("Finish project", "high")
        task_id = agent_module._tasks[0]["id"]
        result = agent_module.tool_complete_task(task_id)
        assert result["status"] == "success"
        assert result["task"]["completed"] is True

    def test_complete_nonexistent_task(self):
        result = agent_module.tool_complete_task(9999)
        assert result["status"] == "error"
        assert "not found" in result["message"]


# ---------------------------------------------------------------------------
# Reminder tests
# ---------------------------------------------------------------------------

class TestReminders:
    def test_add_reminder(self):
        result = agent_module.tool_add_reminder(
            "Team standup", "2024-12-20T09:00:00"
        )
        assert result["status"] == "success"
        assert result["reminder"]["message"] == "Team standup"

    def test_list_reminders_sorted(self):
        agent_module.tool_add_reminder("Meeting B", "2024-12-25T10:00:00")
        agent_module.tool_add_reminder("Meeting A", "2024-12-20T09:00:00")
        result = agent_module.tool_list_reminders()
        assert result["count"] == 2
        # Should be sorted by date (A before B)
        assert result["reminders"][0]["message"] == "Meeting A"


# ---------------------------------------------------------------------------
# Datetime tool
# ---------------------------------------------------------------------------

class TestDatetime:
    def test_get_datetime_returns_keys(self):
        result = agent_module.tool_get_datetime()
        assert "datetime" in result
        assert "date" in result
        assert "time" in result
