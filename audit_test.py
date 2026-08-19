"""
Comprehensive audit script for Todo MCP server:
1. Valid & Invalid/edge-case tests for every tool:
   - add_task (valid, empty string, title > 200 chars, invalid priority)
   - list_tasks (valid all, valid pending, valid done, invalid status)
   - complete_task (valid existing id, non-existent id, invalid id type / <= 0, already completed)
2. Persistence check across server kill & restart:
   - Session 1: Add 3 tasks, list them, complete task 1, list tasks.
   - Kill Session 1.
   - Session 2 (fresh server instance): Connect and list tasks, complete task 2, add task 4, list tasks.
   - Verify all tasks and completed timestamps survived across process termination.
"""
import asyncio
import json
import os
import sys

# Fix Windows console encoding
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER_DIR = os.path.dirname(os.path.abspath(__file__))
TASKS_FILE = os.path.join(SERVER_DIR, "tasks.json")

def cleanup():
    if os.path.exists(TASKS_FILE):
        os.remove(TASKS_FILE)

async def test_session_1():
    print("==================================================")
    print("SESSION 1: Valid & Edge-Case Calls + Initial Tasks")
    print("==================================================")
    
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["server.py"],
        cwd=SERVER_DIR,
    )
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            # --- TOOL 1: add_task ---
            print("\n>>> Testing Tool: add_task")
            
            # 1a. Valid calls (adding 3 initial tasks)
            print("\n[Valid 1] add_task(title='Implement authentication module', priority='high')")
            r = await session.call_tool("add_task", {"title": "Implement authentication module", "priority": "high"})
            print("Response:\n" + r.content[0].text)
            
            print("\n[Valid 2] add_task(title='Write API documentation', priority='medium')")
            r = await session.call_tool("add_task", {"title": "Write API documentation", "priority": "medium"})
            print("Response:\n" + r.content[0].text)

            print("\n[Valid 3] add_task(title='Refactor database indices', priority='low')")
            r = await session.call_tool("add_task", {"title": "Refactor database indices", "priority": "low"})
            print("Response:\n" + r.content[0].text)
            
            # 1b. Edge cases / Invalid calls for add_task
            print("\n[Edge Case: Empty String] add_task(title='')")
            r = await session.call_tool("add_task", {"title": ""})
            print("Response:\n" + r.content[0].text)
            
            print("\n[Edge Case: Whitespace Only] add_task(title='   ')")
            r = await session.call_tool("add_task", {"title": "   "})
            print("Response:\n" + r.content[0].text)

            print("\n[Edge Case: Title > 200 chars] add_task(title='A' * 205)")
            r = await session.call_tool("add_task", {"title": "A" * 205})
            print("Response:\n" + r.content[0].text)

            print("\n[Edge Case: Invalid Priority] add_task(title='Test task', priority='urgent')")
            r = await session.call_tool("add_task", {"title": "Test task", "priority": "urgent"})
            print("Response:\n" + r.content[0].text)

            # --- TOOL 2: list_tasks ---
            print("\n>>> Testing Tool: list_tasks")
            
            print("\n[Valid: all] list_tasks(status='all')")
            r = await session.call_tool("list_tasks", {"status": "all"})
            print("Response:\n" + r.content[0].text)

            print("\n[Valid: pending] list_tasks(status='pending')")
            r = await session.call_tool("list_tasks", {"status": "pending"})
            print("Response:\n" + r.content[0].text)

            print("\n[Valid: done (none yet)] list_tasks(status='done')")
            r = await session.call_tool("list_tasks", {"status": "done"})
            print("Response:\n" + r.content[0].text)

            print("\n[Edge Case: Invalid Status] list_tasks(status='in-progress')")
            r = await session.call_tool("list_tasks", {"status": "in-progress"})
            print("Response:\n" + r.content[0].text)

            # --- TOOL 3: complete_task ---
            print("\n>>> Testing Tool: complete_task")

            print("\n[Valid] complete_task(task_id=1)")
            r = await session.call_tool("complete_task", {"task_id": 1})
            print("Response:\n" + r.content[0].text)

            print("\n[Edge Case: Already Completed] complete_task(task_id=1)")
            r = await session.call_tool("complete_task", {"task_id": 1})
            print("Response:\n" + r.content[0].text)

            print("\n[Edge Case: Non-Existent ID] complete_task(task_id=999)")
            r = await session.call_tool("complete_task", {"task_id": 999})
            print("Response:\n" + r.content[0].text)

            print("\n[Edge Case: Invalid ID <= 0] complete_task(task_id=-5)")
            r = await session.call_tool("complete_task", {"task_id": -5})
            print("Response:\n" + r.content[0].text)

            print("\n[Listing after completing Task 1] list_tasks(status='all')")
            r = await session.call_tool("list_tasks", {"status": "all"})
            print("Response:\n" + r.content[0].text)

    print("\n--> Session 1 closed. Server process terminated (killed).")

async def test_session_2():
    print("\n==================================================")
    print("SESSION 2: Restarting Server & Verifying Persistence")
    print("==================================================")
    
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["server.py"],
        cwd=SERVER_DIR,
    )
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            print("\n[Verify Persistence: list_tasks on fresh startup]")
            r = await session.call_tool("list_tasks", {"status": "all"})
            print("Response:\n" + r.content[0].text)

            print("\n[Action in new session: complete_task(task_id=2)]")
            r = await session.call_tool("complete_task", {"task_id": 2})
            print("Response:\n" + r.content[0].text)

            print("\n[Action in new session: add_task(title='Deploy to Smithery', priority='high')]")
            r = await session.call_tool("add_task", {"title": "Deploy to Smithery", "priority": "high"})
            print("Response:\n" + r.content[0].text)

            print("\n[Final list in new session] list_tasks(status='all')")
            r = await session.call_tool("list_tasks", {"status": "all"})
            print("Response:\n" + r.content[0].text)

    print("\n--> Session 2 closed successfully.")

async def main():
    cleanup()
    await test_session_1()
    await test_session_2()
    
    print("\n==================================================")
    print("RAW JSON STORAGE VERIFICATION (tasks.json on disk):")
    print("==================================================")
    if os.path.exists(TASKS_FILE):
        with open(TASKS_FILE, "r", encoding="utf-8") as f:
            print(f.read())
    else:
        print("ERROR: tasks.json not found!")

if __name__ == "__main__":
    asyncio.run(main())
