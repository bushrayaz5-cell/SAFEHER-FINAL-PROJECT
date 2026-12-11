"""MCP client that launches the local SafeHer MCP server over stdio."""
import sys
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]
SERVER_FILE = ROOT / "mcp_server" / "server.py"


async def call_safeher_tool(tool_name: str, arguments: dict):
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(SERVER_FILE)],
        cwd=str(ROOT),
    )
    async with stdio_client(params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments=arguments)
            if result.isError:
                raise RuntimeError(f"MCP tool failed: {tool_name}")
            parts = []
            for item in result.content:
                if hasattr(item, "text"):
                    parts.append(item.text)
            if not parts:
                return {"result": "No text result returned by MCP tool."}
            import json
            try:
                return json.loads("\n".join(parts))
            except json.JSONDecodeError:
                return {"result": "\n".join(parts)}
