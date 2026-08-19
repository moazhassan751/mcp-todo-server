"""
Test script: exercises all three tools of the Todo MCP server via stdio.
Uses the MCP Python SDK client to connect, call each tool, and print results.
"""
import asyncio
import json
import os
import sys

# Fix Windows console encoding for emoji output
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["server.py"],
        cwd=os.path.dirname(os.path.abspath(__file__)),
    )

    print("Connecting to Todo MCP server...")
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # Discover tools
            tools = await session.list_tools()
            print(f"\n=== Discovered {len(tools.tools)} tools ===")
            for t in tools.tools:
                print(f"  • {t.name}: {t.description[:90]}...")

            # --- Test 1: add_task ---
            print("\n\n--- Test 1: add_task('Write MCP report', priority='high') ---")
            r1 = await session.call_tool("add_task", {"title": "Write MCP report", "priority": "high"})
            for c in r1.content:
                print(c.text if hasattr(c, "text") else c)

            # --- Test 2: add_task (second task) ---
            print("\n--- Test 2: add_task('Review lecture notes') ---")
            r2 = await session.call_tool("add_task", {"title": "Review lecture notes"})
            for c in r2.content:
                print(c.text if hasattr(c, "text") else c)

            # --- Test 3: add_task (third task, low priority) ---
            print("\n--- Test 3: add_task('Buy coffee', priority='low') ---")
            r3 = await session.call_tool("add_task", {"title": "Buy coffee", "priority": "low"})
            for c in r3.content:
                print(c.text if hasattr(c, "text") else c)

            # --- Test 4: list_tasks (all) ---
            print("\n--- Test 4: list_tasks(status='all') ---")
            r4 = await session.call_tool("list_tasks", {"status": "all"})
            for c in r4.content:
                print(c.text if hasattr(c, "text") else c)

            # --- Test 5: complete_task ---
            print("\n--- Test 5: complete_task(task_id=1) ---")
            r5 = await session.call_tool("complete_task", {"task_id": 1})
            for c in r5.content:
                print(c.text if hasattr(c, "text") else c)

            # --- Test 6: list_tasks (pending only) ---
            print("\n--- Test 6: list_tasks(status='pending') ---")
            r6 = await session.call_tool("list_tasks", {"status": "pending"})
            for c in r6.content:
                print(c.text if hasattr(c, "text") else c)

            # --- Test 7: Edge cases ---
            print("\n--- Test 7: add_task('') — empty title ---")
            r7 = await session.call_tool("add_task", {"title": ""})
            for c in r7.content:
                print(c.text if hasattr(c, "text") else c)

            print("\n--- Test 8: complete_task(task_id=999) — non-existent ---")
            r8 = await session.call_tool("complete_task", {"task_id": 999})
            for c in r8.content:
                print(c.text if hasattr(c, "text") else c)

    print("\n\n=== All tests completed! ===")


if __name__ == "__main__":
    # Clean up any leftover tasks from previous test runs
    tasks_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tasks.json")
    if os.path.exists(tasks_file):
        os.remove(tasks_file)
    asyncio.run(main())
