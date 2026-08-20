# Presentation & Code Walkthrough Guide: Todo MCP Server

---

## 1. The Big Picture

### What Problem Does MCP Solve?
Imagine buying a new electronic device, but every single brand uses a completely different charging cable. You would need dozens of incompatible adapters just to charge your phone, laptop, and headphones. USB-C solved this by creating one single standard cable that works with everything. 

Model Context Protocol (MCP) does the exact same thing for Artificial Intelligence. Before MCP, if you wanted an AI like Claude, ChatGPT, or Cursor to connect to your local files, database, or todo list, developers had to write custom, proprietary glue code for every single AI app. MCP is the universal USB-C cable for AI: write your tool once as an MCP server, and any MCP-compatible AI client can immediately plug in and use it.

### What My Specific Server Does
It gives the AI a persistent notepad where it can create tasks with priority levels, view and filter existing tasks, and check them off when finished, keeping all data safely stored on my computer even after the program closes.

### System Architecture Diagram
```
+-------------------------------------------------------------------+
| USER (You)                                                        |
| Prompt: "Add a high priority task to finish the MCP presentation" |
+-------------------------------------------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
| AI CLIENT (Claude Desktop, Cursor, Antigravity IDE)               |
| Decides which tool to call and prepares the arguments             |
+-------------------------------------------------------------------+
                                  |
                   JSON-RPC 2.0 message over stdio (pipes)
                                  v
+-------------------------------------------------------------------+
| MY MCP SERVER (server.py via FastMCP)                             |
| 1. Receives request                                               |
| 2. Validates parameters                                           |
| 3. Executes tool logic (add_task / list_tasks / complete_task)    |
| 4. Reads / Writes to local storage (tasks.json)                   |
+-------------------------------------------------------------------+
                                  |
                   Formatted text response over stdio
                                  v
+-------------------------------------------------------------------+
| AI CLIENT                                                         |
| Reads tool result and formulates a friendly answer to the user    |
+-------------------------------------------------------------------+
                                  |
                                  v
+-------------------------------------------------------------------+
| USER                                                              |
| AI: "I have added 'finish the MCP presentation' as task #1."      |
+-------------------------------------------------------------------+
```

---

## 2. Line-by-Line Code Walkthrough

### Module Docstring & File Header

CODE:
```python
"""
Simple MCP Todo Server — A persistent todo-list manager built with FastMCP.

This MCP server provides three tools for managing tasks:
  - add_task: Create a new task with optional priority
  - list_tasks: View all tasks, optionally filtered by status
  - complete_task: Mark a task as done by its ID

Tasks persist across sessions via a local JSON file (tasks.json).
"""
```

IN PLAIN WORDS:
This is a standard Python docstring at the top of the file explaining the purpose of the server and summarizing the three tools it provides.

WHY IT MATTERS:
It documents the module for any developer opening the codebase and sets clear expectations of what the script accomplishes.

---

### Imports

CODE:
```python
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
```

IN PLAIN WORDS:
These import built-in Python tools:
- `json` reads and writes structured text files.
- `os` interacts with operating system settings (like environment variables).
- `datetime` and `timezone` generate accurate UTC timestamps when tasks are created or completed.
- `Path` from `pathlib` handles file paths cleanly across Windows, Mac, and Linux.
- `Literal` from `typing` specifies an exact list of allowed text choices (like `"low"`, `"medium"`, or `"high"`).

WHY IT MATTERS:
Without these standard libraries, we would not be able to save files, record timestamps, or declare strict parameter options for our functions.

---

CODE:
```python
from mcp.server.fastmcp import FastMCP
```

IN PLAIN WORDS:
This imports `FastMCP`, which is the official high-level Python framework for building MCP servers. 

WHY IT MATTERS:
Without FastMCP, we would have to manually parse raw JSON-RPC network strings, manually construct error schemas, and manually register tools. FastMCP automates all the protocol plumbing with simple Python decorators.

---

### Configuration & Path Setup

CODE:
```python
# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

TASKS_FILE = Path(os.environ.get("TODO_FILE", "tasks.json"))
```

IN PLAIN WORDS:
This sets the filepath where tasks are saved. It checks if an environment variable named `TODO_FILE` exists. If not, it defaults to a file named `tasks.json` in the current folder.

WHY IT MATTERS:
This allows flexibility. In normal usage, tasks save to `tasks.json`. During automated testing, test scripts can set `TODO_FILE=test_tasks.json` to avoid overwriting real user tasks.

---

### Server Instance Initialization

CODE:
```python
# ---------------------------------------------------------------------------
# FastMCP server instance
# ---------------------------------------------------------------------------

mcp = FastMCP("todo-server")
```

IN PLAIN WORDS:
This creates the MCP server object and gives it the name `"todo-server"`.

WHY IT MATTERS:
This `mcp` object acts as the central coordinator. It registers our tools, negotiates connections with AI clients, and runs the communication loop.

---

### Helper Function: `_load_tasks`

CODE:
```python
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
```

IN PLAIN WORDS:
This helper reads the `tasks.json` file from disk and converts the JSON text into a Python list of dictionaries. If the file does not exist yet, or if someone accidentally corrupted the JSON syntax, it safely catches the error and returns an empty list `[]` instead of crashing the server.

WHY IT MATTERS:
Without this defensive error handling, a missing or malformed storage file would throw an unhandled exception and immediately kill the server process during an active AI session.

---

### Helper Function: `_save_tasks`

CODE:
```python
def _save_tasks(tasks: list[dict]) -> None:
    """Persist the task list to disk as pretty-printed JSON."""
    TASKS_FILE.write_text(
        json.dumps(tasks, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
```

IN PLAIN WORDS:
This helper takes the updated Python list of tasks, converts it into nicely formatted (indented) JSON text, and writes it directly to `tasks.json` using UTF-8 encoding.

WHY IT MATTERS:
This guarantees persistence. Every time a task is added or completed, changes are written to the physical drive immediately so no data is lost if the server stops.

---

### Helper Function: `_next_id`

CODE:
```python
def _next_id(tasks: list[dict]) -> int:
    """Return the next available integer task ID."""
    if not tasks:
        return 1
    return max(t.get("id", 0) for t in tasks) + 1
```

IN PLAIN WORDS:
This calculates the next unique number ID for a new task. If there are no tasks, it starts at 1. Otherwise, it finds the highest existing ID number and adds 1.

WHY IT MATTERS:
Every task needs a clean, permanent, unique identifier so the AI and user can reference it (e.g., "complete task 2") without ambiguity.

---

### Tool 1: `add_task`

CODE:
```python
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
```

IN PLAIN WORDS:
- `@mcp.tool()` is a decorator (a special Python label that registers the function with the MCP server).
- `title: str` specifies that the task name must be text.
- `priority: Literal["low", "medium", "high"] = "medium"` restricts priority to only those three words, defaulting to `"medium"`.
- The docstring explains the tool's purpose to both humans and the AI model.

WHY IT MATTERS:
FastMCP inspects the function signature, type hints, and docstring to automatically generate a JSON Schema. The AI client reads this schema to understand what arguments are required before calling the tool.

---

CODE:
```python
    # --- Input validation ---
    if not title or not title.strip():
        return "Error: Task title cannot be empty."
    title = title.strip()
    if len(title) > 200:
        return "Error: Task title must be 200 characters or fewer."
    if priority not in ("low", "medium", "high"):
        return f"Error: Invalid priority '{priority}'. Choose low, medium, or high."
```

IN PLAIN WORDS:
This checks the incoming data:
1. Rejects blank titles or strings with only spaces.
2. Removes extra whitespace around the title.
3. Rejects titles longer than 200 characters to prevent accidental spam or memory issues.
4. Double-checks that the priority is valid.

WHY IT MATTERS:
LLMs sometimes generate hallucinated or boundary-breaking inputs. Validating inputs at the server level ensures database hygiene and provides clear error feedback back to the AI.

---

CODE:
```python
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
        f"Task added!\n"
        f"  ID:       {new_task['id']}\n"
        f"  Title:    {new_task['title']}\n"
        f"  Priority: {new_task['priority']}\n"
        f"  Status:   pending"
    )
```

IN PLAIN WORDS:
1. Loads existing tasks from disk.
2. Creates a new dictionary with a fresh ID, the given title and priority, `"pending"` status, and an exact UTC creation timestamp.
3. Appends the task and writes everything back to disk.
4. Returns a clean, human-readable confirmation string that gets sent back to the AI.

WHY IT MATTERS:
This completes the creation lifecycle and gives the AI structured text confirmation that it can summarize for the user.

---

### Tool 2: `list_tasks`

CODE:
```python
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
        return "No tasks yet. Use add_task to create one!"

    if status != "all":
        tasks = [t for t in tasks if t.get("status") == status]

    if not tasks:
        return f"No tasks with status '{status}'."
```

IN PLAIN WORDS:
1. Registers the `list_tasks` tool with an optional `status` parameter (defaults to `"all"`).
2. Validates that the requested status filter is valid.
3. Loads the tasks from `tasks.json`.
4. If there are no tasks at all, returns a helpful notice.
5. If a specific filter was requested (`"pending"` or `"done"`), filters the list to only include matching tasks.

WHY IT MATTERS:
This allows the AI to inspect task state flexibly. The AI can query only pending tasks when deciding what work remains, or query all tasks for a full status report.

---

CODE:
```python
    # Build a readable table
    lines = [f"Tasks ({status}) — {len(tasks)} found:\n"]
    lines.append(f"{'ID':>4}  {'Status':<9} {'Priority':<8} {'Title'}")
    lines.append(f"{'—'*4}  {'—'*9} {'—'*8} {'—'*40}")
    for t in tasks:
        status_text = t.get("status", "pending")
        lines.append(
            f"{t['id']:>4}  {status_text:<9} {t['priority']:<8} {t['title']}"
        )

    return "\n".join(lines)
```

IN PLAIN WORDS:
This formats the filtered tasks into a clean, aligned text table with column headers for ID, Status, Priority, and Title.

WHY IT MATTERS:
Structured text tables are easy for LLMs to parse and easy for human users to read when the AI displays them in the chat window.

---

### Tool 3: `complete_task`

CODE:
```python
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
```

IN PLAIN WORDS:
1. Registers the `complete_task` tool expecting an integer `task_id`.
2. Verifies that `task_id` is a positive number.
3. Loads the task list, returning an error if the list is empty.

WHY IT MATTERS:
Prevents invalid lookups (like negative numbers or 0) and prevents attempts to complete tasks on an empty dataset.

---

CODE:
```python
    for task in tasks:
        if task.get("id") == task_id:
            if task.get("status") == "done":
                return f"Task {task_id} ('{task['title']}') is already marked as done."
            task["status"] = "done"
            task["completed_at"] = datetime.now(timezone.utc).isoformat()
            _save_tasks(tasks)
            return (
                f"Task {task_id} completed!\n"
                f"  Title:        {task['title']}\n"
                f"  Completed at: {task['completed_at']}"
            )

    # Task not found — provide helpful feedback
    valid_ids = [t["id"] for t in tasks]
    return (
        f"Error: No task with ID {task_id}. "
        f"Valid IDs: {valid_ids}"
    )
```

IN PLAIN WORDS:
1. Loops through the tasks looking for a matching `id`.
2. If found and already marked done, it informs the user without altering the timestamp (idempotent behavior).
3. If pending, updates `status` to `"done"`, records the completion timestamp, saves to disk, and returns a confirmation.
4. If no task matches the ID, it returns a descriptive error message listing all valid IDs that currently exist.

WHY IT MATTERS:
Providing the list of valid IDs in the error message allows the AI model to self-correct if it guessed the wrong ID number.

---

### Main Entry Point

CODE:
```python
# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run()
```

IN PLAIN WORDS:
When this script is run directly from the command line (`python server.py`), `mcp.run()` starts the server listening for incoming JSON-RPC requests on standard input (`stdin`) and responding on standard output (`stdout`).

WHY IT MATTERS:
This is the ignition switch. Without this block, the server would simply define functions and exit immediately.

---

## 3. How a Request Actually Flows (Step by Step)

Here is the exact journey of what happens when you ask an AI assistant to add a task:

```
Step 1: User Prompt
  You type: "Remind me to submit the assignment with high priority"
      |
Step 2: AI Tool Selection
  The AI (Claude/Cursor) reads its available tools and recognizes that
  `add_task` matches your request. It generates a structured tool call.
      |
Step 3: JSON-RPC Message Sent Over stdio
  The AI client sends a JSON message into the standard input of `server.py`:
  {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {
      "name": "add_task",
      "arguments": {
        "title": "Submit the assignment",
        "priority": "high"
      }
    }
  }
      |
Step 4: Server Execution
  1. FastMCP receives and parses the JSON message.
  2. It verifies the arguments match the type definitions (title is str, priority is 'high').
  3. It calls `add_task("Submit the assignment", priority="high")`.
  4. `add_task` loads `tasks.json`, creates task #1, and writes the updated list back to disk.
  5. The function returns a confirmation text string.
      |
Step 5: JSON-RPC Response Sent Back
  The server outputs a JSON message to stdout:
  {
    "jsonrpc": "2.0",
    "id": 1,
    "result": {
      "content": [
        {
          "type": "text",
          "text": "Task added!\n  ID: 1\n  Title: Submit the assignment\n  Priority: high\n  Status: pending"
        }
      ]
    }
  }
      |
Step 6: AI Responds to You
  The AI client reads the result and tells you:
  "I have added 'Submit the assignment' to your todo list with high priority (Task ID: 1)."
```

---

## 4. Key MCP Concepts (Memorization Ready)

Say these short definitions aloud when asked:

- **MCP (Model Context Protocol):** An open standard that lets AI models securely connect to external tools and data sources using a universal protocol.
- **MCP Client:** The AI interface (like Claude Desktop, Cursor, or Antigravity IDE) that initiates requests and consumes tools.
- **MCP Server:** A standalone program (like our `server.py`) that exposes specific tools, resources, or prompts to AI clients.
- **Tool:** An executable function exposed by an MCP server that allows the AI to perform actions (e.g., adding or completing tasks).
- **FastMCP:** The high-level Python SDK that automatically converts Python functions into MCP-compliant tools with auto-generated schemas.
- **stdio Transport:** A communication mechanism where the client runs the server as a child process and communicates via standard input (`stdin`) and standard output (`stdout`).
- **JSON-RPC:** A lightweight data format where requests and responses are sent as JSON objects containing an action name, arguments, and an ID.
- **MCP Inspector:** An interactive, browser-based developer tool used to test and inspect MCP servers without needing an LLM.

---

## 5. Likely Instructor Questions & Direct Answers

### Q1: Why did you use FastMCP instead of writing raw JSON-RPC handling?
**Answer:** "FastMCP handles all the low-level protocol boilerplate—like JSON-RPC message framing, error serialization, and schema reflection—using standard Python type hints and docstrings. This lets me focus entirely on core business logic while ensuring strict compliance with the MCP specification."

### Q2: How does the AI know what parameters a tool requires?
**Answer:** "When the client connects, it calls the MCP `tools/list` endpoint. FastMCP automatically converts our Python function signature, type annotations, and docstrings into a standard JSON Schema describing each argument, its type, constraints, and default values."

### Q3: What is the difference between a Tool, a Resource, and a Prompt in MCP?
**Answer:** 
- "A **Tool** is an executable action that can have side effects (like adding a task or updating state).
- A **Resource** is read-only data provided as context (like reading a file or database record).
- A **Prompt** is a reusable template or shortcut provided by the server to guide user interactions."

### Q4: Why did you use a local JSON file instead of an SQLite or PostgreSQL database?
**Answer:** "For a lightweight, single-user local MCP server, a local JSON file provides zero-dependency persistence that is human-readable, simple to inspect during audits, and easy to reset across test runs. For production multi-user scaling, replacing the storage helper functions with SQLite or PostgreSQL would take only a few lines of code."

### Q5: What happens if two clients call `add_task` at the exact same moment?
**Answer:** "In the current stdio architecture, the server runs as a dedicated single-process instance per client session. However, if two concurrent threads accessed the same `tasks.json` file simultaneously, a race condition could occur during file writes. To solve this in a production multi-threaded setup, we would implement file locking or use an atomic ACID database like SQLite."

### Q6: What is stdio transport and why is it preferred over HTTP for local servers?
**Answer:** "stdio runs directly over standard input and output streams. The AI client launches the server as a local child process. It requires no network configuration, no open ports, no firewall permissions, and no authentication tokens, making it the most secure and frictionless transport for local desktop integrations."

### Q7: What happens if the `tasks.json` file gets corrupted?
**Answer:** "Our `_load_tasks()` function wraps file reading inside a `try...except (json.JSONDecodeError, OSError)` block. If the file is missing or corrupted, it safely falls back to returning an empty list `[]` instead of crashing the server process."

### Q8: How does input validation work in your server?
**Answer:** "Validation happens in two layers: First, FastMCP and Pydantic validate data types before function execution (e.g., ensuring `priority` is one of `'low'`, `'medium'`, or `'high'`). Second, our function logic validates semantic constraints, such as verifying task titles are non-empty and under 200 characters."

---

## 6. What I Would Improve With More Time

When asked what you would enhance in the future, mention these points:

1. **Database Backend & Atomic Locking:** Replace the raw `tasks.json` file with an SQLite database using WAL (Write-Ahead Logging) mode to guarantee thread safety, atomic transactions, and support for thousands of records.
2. **Additional CRUD Tools:** Implement `delete_task`, `edit_task_title`, `set_due_date`, and batch operations (`clear_completed_tasks`).
3. **Search & Pagination:** Add a `search_tasks(keyword)` tool and implement limit/offset pagination in `list_tasks` to handle large task histories efficiently without filling the LLM context window.
4. **Remote SSE Transport:** Add Server-Sent Events (SSE) / HTTP transport support so the server can be deployed to a remote cloud host (like Glama or Docker containers) for team sharing.

---

## 7. 90-Second Spoken Presentation Script

Read this script during your opening presentation:

> "Hello everyone. Today I'm presenting my Model Context Protocol server project: the Todo MCP Server.
>
> To understand why this matters, we first need to look at what MCP solves. Traditionally, connecting an AI model to local tools or data required writing custom, proprietary integrations for every individual AI application. The Model Context Protocol changes that by acting like a universal USB-C standard for AI. You build your server once, and any MCP-compliant client—such as Claude Desktop, Cursor, or Antigravity IDE—can instantly discover and use your tools.
>
> My server provides a persistent task management system. It exposes three core tools: `add_task` to create prioritized tasks, `list_tasks` with flexible status filtering, and `complete_task` to mark items as done.
>
> I built this in Python using the official `FastMCP` SDK. FastMCP automatically converts my Python functions, type annotations, and docstrings into standard JSON schemas that the AI model can read. The server communicates via the `stdio` transport layer, exchanging JSON-RPC 2.0 messages over standard input and output.
>
> All task data is saved persistently to a local JSON file, meaning task state survives across independent client sessions, server restarts, and process crashes. I have also built an automated test suite verifying edge-case handling, parameter boundaries, and cross-session persistence.
>
> I am now ready to walk through the code and demonstrate live tool execution."
