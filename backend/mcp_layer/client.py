"""Synchronous facade over an official MCP SDK stdio session."""
import asyncio
import sys
import threading
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = Path(__file__).parent


class MCPError(RuntimeError):
    pass


class MCPClient:

    def __init__(self, server_path=HERE / "server.py", db_path=HERE.parent / "memory.db", timeout=30):
        self.params = StdioServerParameters(command=sys.executable, args=[str(server_path), str(db_path)])
        self.timeout = timeout
        self.tools = []
        self.error = None
        self._session = None
        self._thread = None
        self._lock = threading.Lock()

    def connect(self):
        """Start the server process and discover its tools. Returns True on success."""
        with self._lock:
            if self._session:
                return True
            self._ready = threading.Event()
            self._loop = asyncio.new_event_loop()
            self._thread = threading.Thread(target=self._run, daemon=True)
            self._thread.start()
            self._ready.wait(self.timeout)
            return self._session is not None

    def _run(self):
        try:
            self._loop.run_until_complete(self._serve())
        except Exception as exc:
            self.error = type(exc).__name__
        finally:
            self._session = None
            self._ready.set()
            self._loop.close()

    async def _serve(self):
        self._stop = asyncio.Event()
        async with stdio_client(self.params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                self.tools = [t.name for t in (await session.list_tools()).tools]
                self._session, self.error = session, None
                self._ready.set()
                await self._stop.wait()

    def call(self, name, arguments):
        if not self.connect():
            raise MCPError(f"MCP server unavailable ({self.error})")
        future = asyncio.run_coroutine_threadsafe(
            self._session.call_tool(name, arguments), self._loop
        )
        try:
            result = future.result(self.timeout)
        except Exception as exc:
            future.cancel()
            raise MCPError(f"{name} call failed: {type(exc).__name__}") from exc
        text = "\n".join(c.text for c in result.content if c.type == "text")
        if result.isError:
            raise MCPError(text)
        return text

    def close(self):
        if self._session:
            self._loop.call_soon_threadsafe(self._stop.set)
            self._thread.join(self.timeout)

    def status(self):
        return {"connected": self._session is not None, "tools": self.tools, "error": self.error}


mcp_client = MCPClient()
