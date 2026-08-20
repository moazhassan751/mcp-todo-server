# Todo MCP Server

A persistent task management server implementing the Model Context Protocol (MCP) using Python and FastMCP.

## Overview

This project implements a Model Context Protocol (MCP) server designed for task tracking and management. Built as an educational and practical implementation of MCP using the official Python SDK (`FastMCP`), it provides stateful tool execution over the standard input/output (stdio) transport layer. Task records are persisted locally in structured JSON format (`tasks.json`), allowing state to remain consistent across independent client sessions and process restarts.

## Tools

The server exposes three core tools for task lifecycle management:

| Tool | Description | Parameters |
| --- | --- | --- |
| `add_task` | Add a new task to the todo list. | `title` (string, required): Short description of the task (1-200 characters).<br>`priority` (string, optional): Urgency level (`low`, `medium`, `high`). Default: `"medium"`. |
| `list_tasks` | List tasks from the todo list with optional status filtering. | `status` (string, optional): Filter by task status (`all`, `pending`, `done`). Default: `"all"`. |
| `complete_task` | Mark a task as done by its numeric ID. | `task_id` (integer, required): Positive integer ID corresponding to the target task. |

## Requirements

- Python 3.10 or higher
- `mcp[cli]>=1.28,<2`

## Installation

1. Clone the repository:

```bash
git clone https://github.com/moazhassan751/mcp-todo-server.git
cd mcp-todo-server
```

2. Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

3. Install required dependencies:

```bash
pip install -r requirements.txt
```

### Running the Server

Run directly via stdio transport:

```bash
python server.py
```

Run using the MCP Inspector development interface:

```bash
mcp dev server.py
```

### MCP Client Configuration

To integrate this server with MCP-compatible clients, add the server configuration below with the absolute path to `server.py`.

#### Claude Desktop

Add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "todo-server": {
      "command": "python",
      "args": ["/absolute/path/to/server.py"]
    }
  }
}
```

#### Cursor

Add to `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "todo-server": {
      "command": "python",
      "args": ["/absolute/path/to/server.py"]
    }
  }
}
```

#### Antigravity IDE

Add to `.agents/mcp_config.json`:

```json
{
  "mcpServers": {
    "todo-server": {
      "command": "python",
      "args": ["/absolute/path/to/server.py"]
    }
  }
}
```
