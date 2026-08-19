"""
Simple MCP Todo Server — A persistent todo-list manager built with FastMCP.

This MCP server provides three tools for managing tasks:
  - add_task: Create a new task with optional priority
  - list_tasks: View all tasks, optionally filtered by status
  - complete_task: Mark a task as done by its ID

Tasks persist across sessions via a local JSON file (tasks.json).
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from mcp.server.fastmcp import FastMCP

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

TASKS_FILE = Path(os.environ.get("TODO_FILE", "tasks.json"))

# ---------------------------------------------------------------------------
# FastMCP server instance
# ---------------------------------------------------------------------------

mcp = FastMCP("todo-server")

# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------


def _load_tasks() -> list[dict]:
    """Load tasks from the JSON file. Returns an empty list if the file
    doesn't exist or is corrupt."""
    if not TASKS_FILE.exists():
        return []
    try:
        data = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            return []
        return data
    except (json.JSONDecodeError, OSError):
        return []


def _save_tasks(tasks: list[dict]) -> None:
    """Persist the task list to disk as pretty-printed JSON."""
    TASKS_FILE.write_text(
        json.dumps(tasks, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def _next_id(tasks: list[dict]) -> int:
    """Return the next available integer task ID."""
    if not tasks:
        return 1
    return max(t.get("id", 0) for t in tasks) + 1


# ---------------------------------------------------------------------------
# MCP Tools
# ---------------------------------------------------------------------------


@mcp.tool()
def add_task(
    title: str,
    priority: Literal["low", "medium", "high"] = "medium",
) -> str:
    """Add a new task to the todo list.

    Args:
        title: A short description of the task (1-200 characters).
        priority: Urgency level — one of 'low', 'medium', or 'high'.
                  Defaults to 'medium'.

    Returns:
        A confirmation message with the new task's ID and details.
    """
    # --- Input validation ---
    if not title or not title.strip():
        return "Error: Task title cannot be empty."
    title = title.strip()
    if len(title) > 200:
        return "Error: Task title must be 200 characters or fewer."
    if priority not in ("low", "medium", "high"):
        return f"Error: Invalid priority '{priority}'. Choose low, medium, or high."

    tasks = _load_tasks()
    new_task = {
        "id": _next_id(tasks),
        "title": title,
        "priority": priority,
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "completed_at": None,
    }
    tasks.append(new_task)
    _save_tasks(tasks)

    return (
        f"✅ Task added!\n"
        f"  ID:       {new_task['id']}\n"
        f"  Title:    {new_task['title']}\n"
        f"  Priority: {new_task['priority']}\n"
        f"  Status:   pending"
    )


@mcp.tool()
def list_tasks(
    status: Literal["all", "pending", "done"] = "all",
) -> str:
    """List tasks from the todo list with optional status filtering.

    Args:
        status: Filter by task status — 'all', 'pending', or 'done'.
                Defaults to 'all'.

    Returns:
        A formatted table of matching tasks, or a message if none are found.
    """
    if status not in ("all", "pending", "done"):
        return f"Error: Invalid status filter '{status}'. Choose all, pending, or done."

    tasks = _load_tasks()
    if not tasks:
        return "📋 No tasks yet. Use add_task to create one!"

    if status != "all":
        tasks = [t for t in tasks if t.get("status") == status]

    if not tasks:
        return f"📋 No tasks with status '{status}'."

    # Build a readable table
    lines = [f"📋 Tasks ({status}) — {len(tasks)} found:\n"]
    lines.append(f"{'ID':>4}  {'Status':<9} {'Priority':<8} {'Title'}")
    lines.append(f"{'—'*4}  {'—'*9} {'—'*8} {'—'*40}")
    for t in tasks:
        status_icon = "✅" if t.get("status") == "done" else "⏳"
        lines.append(
            f"{t['id']:>4}  {status_icon} {t['status']:<6} {t['priority']:<8} {t['title']}"
        )

    return "\n".join(lines)


@mcp.tool()
def complete_task(task_id: int) -> str:
    """Mark a task as done by its numeric ID.

    Args:
        task_id: The integer ID of the task to complete (shown in list_tasks).

    Returns:
        A confirmation message, or an error if the task ID is invalid.
    """
    if not isinstance(task_id, int) or task_id < 1:
        return "Error: task_id must be a positive integer."

    tasks = _load_tasks()
    if not tasks:
        return "Error: No tasks exist yet. Add one with add_task first."

    for task in tasks:
        if task.get("id") == task_id:
            if task.get("status") == "done":
                return f"Task {task_id} ('{task['title']}') is already marked as done."
            task["status"] = "done"
            task["completed_at"] = datetime.now(timezone.utc).isoformat()
            _save_tasks(tasks)
            return (
                f"✅ Task {task_id} completed!\n"
                f"  Title:        {task['title']}\n"
                f"  Completed at: {task['completed_at']}"
            )

    # Task not found — provide helpful feedback
    valid_ids = [t["id"] for t in tasks]
    return (
        f"Error: No task with ID {task_id}. "
        f"Valid IDs: {valid_ids}"
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run()
