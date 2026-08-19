# 📝 Simple MCP Todo Server

A persistent todo-list manager built as a [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) server using Python's FastMCP SDK. It exposes three tools that any MCP-compatible AI client (Claude Desktop, Cursor, Antigravity IDE) can discover and call.

## What It Does

This server lets an AI assistant manage a simple todo list on your behalf — adding tasks with priorities, listing them with filters, and marking them complete. All tasks persist to a local JSON file (`tasks.json`) so state survives across sessions.

---

## Tools

### `add_task`
Create a new task with an optional priority level.

| Parameter  | Type   | Required | Default    | Description                          |
|------------|--------|----------|------------|--------------------------------------|
| `title`    | string | ✅       | —          | Task description (1-200 chars)       |
| `priority` | string | ❌       | `"medium"` | One of `"low"`, `"medium"`, `"high"` |

**Example input:**
```json
{ "title": "Write MCP report", "priority": "high" }
```

**Example output:**
```
✅ Task added!
  ID:       1
  Title:    Write MCP report
  Priority: high
  Status:   pending
```

### `list_tasks`
View tasks, optionally filtered by status.

| Parameter | Type   | Required | Default | Description                            |
|-----------|--------|----------|---------|----------------------------------------|
| `status`  | string | ❌       | `"all"` | One of `"all"`, `"pending"`, `"done"` |

**Example input:**
```json
{ "status": "pending" }
```

**Example output:**
```
📋 Tasks (pending) — 2 found:

  ID  Status    Priority Title
————  ————————— ———————— ————————————————————————————————————————
   2  ⏳ pending medium   Review lecture notes
   3  ⏳ pending low      Buy coffee
```

### `complete_task`
Mark a task as done by its numeric ID.

| Parameter | Type    | Required | Description                 |
|-----------|---------|----------|-----------------------------|
| `task_id` | integer | ✅       | The ID shown in `list_tasks` |

**Example input:**
```json
{ "task_id": 1 }
```

**Example output:**
```
✅ Task 1 completed!
  Title:        Write MCP report
  Completed at: 2026-08-19T08:42:42.518574+00:00
```

**Error handling examples:**
```
# Empty title
Error: Task title cannot be empty.

# Non-existent task
Error: No task with ID 999. Valid IDs: [1, 2, 3]

# Already completed
Task 1 ('Write MCP report') is already marked as done.
```

---

## Setup Instructions

### Prerequisites
- Python 3.10+
- pip

### Installation

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/simple-mcp-server.git
cd simple-mcp-server

# Install dependencies
pip install -r requirements.txt
```

### Running the Server

**Stdio mode** (default — used by MCP clients):
```bash
python server.py
```

**MCP Inspector** (interactive testing UI):
```bash
mcp dev server.py
# Opens at http://localhost:6274
```

**Automated tests** (via the included test script):
```bash
python test_server.py
```

---

## Connecting to MCP Clients

### Claude Desktop
Add to `claude_desktop_config.json` (macOS: `~/Library/Application Support/Claude/`, Windows: `%APPDATA%/Claude/`):

```json
{
  "mcpServers": {
    "todo-server": {
      "command": "python",
      "args": ["/absolute/path/to/simple-mcp-server/server.py"]
    }
  }
}
```

### Cursor
Add to `.cursor/mcp.json` in your project root:

```json
{
  "mcpServers": {
    "todo-server": {
      "command": "python",
      "args": ["/absolute/path/to/simple-mcp-server/server.py"]
    }
  }
}
```

### Google Antigravity IDE
Add to `.agents/mcp_config.json` in your workspace root:

```json
{
  "mcpServers": {
    "todo-server": {
      "command": "python",
      "args": ["/absolute/path/to/simple-mcp-server/server.py"]
    }
  }
}
```

### Smithery (Remote Deployment)
After deploying to Smithery, configure with:

```json
{
  "mcpServers": {
    "todo-server": {
      "serverUrl": "https://server.smithery.ai/@YOUR_USERNAME/simple-mcp-server/mcp"
    }
  }
}
```

---

## Project Structure

```
simple-mcp-server/
├── server.py           # Main MCP server with 3 tools
├── test_server.py      # Automated test script
├── requirements.txt    # Python dependencies
├── .gitignore          # Git ignore rules
├── Dockerfile          # Docker image for Smithery deployment
├── smithery.yaml       # Smithery deployment configuration
└── README.md           # This file
```

---

## Learnings

1. **FastMCP's type-to-schema magic is powerful but opaque.** The `@mcp.tool()` decorator automatically generates JSON Schema from Python type hints and docstrings — which is fantastic for reducing boilerplate. But when something goes wrong (like the `version` keyword not being accepted in the constructor), the error surfaces deep in the MCP protocol layer, not at the Python level. Reading the SDK source code was necessary to debug.

2. **Windows encoding bites hard.** The default Windows console uses cp1252, which can't render emoji characters (✅, 📋). This caused our test script to crash with a `UnicodeEncodeError` even though the MCP tool itself worked fine. The fix (`sys.stdout.reconfigure(encoding="utf-8")`) is one line, but finding it required understanding the difference between the MCP transport layer (which handles UTF-8 fine) and the terminal layer (which doesn't).

3. **MCP's stdio transport is surprisingly elegant.** The entire protocol runs over stdin/stdout JSON-RPC messages. There's no HTTP server to configure, no ports to open, no CORS headers to fight with. The client spawns the server as a subprocess and they just talk. This makes local development incredibly simple compared to building a REST API, and it's why MCP servers are so easy to plug into different clients.

---

## License

MIT
