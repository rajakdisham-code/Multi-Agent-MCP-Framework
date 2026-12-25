"""MCP server (official SDK, stdio). Never print to stdout: it carries the protocol."""
import ast
import operator
import sqlite3
import sys
from contextlib import closing
from datetime import datetime
from pathlib import Path

import httpx
from mcp.server.fastmcp import FastMCP

DB_PATH = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).parent.parent / "memory.db")
mcp = FastMCP("Multi-Agent MCP Server", log_level="WARNING")

OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod,
    ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos,
}


def _eval(node):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and (abs(right) > 100 or abs(left) > 1e6):
            raise ValueError("Exponent too large")
        return OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_eval(node.operand))
    raise ValueError("Unsupported expression")


@mcp.tool()
def calculator(expression: str) -> str:
    """Evaluate an arithmetic expression, e.g. '(12.5 * 4) - 3'."""
    if len(expression) > 200:
        raise ValueError("Expression too long")
    return str(_eval(ast.parse(expression, mode="eval").body))


@mcp.tool()
def current_time() -> str:
    """Current local date and time."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@mcp.tool()
def search(query: str, limit: int = 3) -> str:
    """Search Wikipedia and return titles with intro extracts."""
    with httpx.Client(transport=httpx.HTTPTransport(retries=2), timeout=10) as client:
        response = client.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query", "format": "json", "generator": "search",
                "gsrsearch": query, "gsrlimit": max(1, min(limit, 5)),
                "prop": "extracts", "exintro": 1, "explaintext": 1, "exchars": 500,
            },
            # Wikimedia policy requires a User-Agent with contact information
            headers={"User-Agent": "multi-agent-mcp/0.2 "
                     "(https://github.com/rajakdisham-code/Multi-Agent-MCP-Framework)"},
        )
    response.raise_for_status()
    pages = response.json().get("query", {}).get("pages", {})
    if not pages:
        return "No results found."
    ranked = sorted(pages.values(), key=lambda p: p["index"])
    return "\n\n".join(f"{p['title']}: {p.get('extract', '')}" for p in ranked)


def _db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS memory "
        "(id INTEGER PRIMARY KEY, session_id TEXT NOT NULL, content TEXT NOT NULL)"
    )
    return conn


@mcp.tool()
def memory_store(session_id: str, content: str) -> str:
    """Store a fact for one session."""
    if not content.strip():
        raise ValueError("Nothing to store")
    with closing(_db()) as conn, conn:
        conn.execute("INSERT INTO memory (session_id, content) VALUES (?, ?)", (session_id, content))
    return "Stored."


@mcp.tool()
def memory_search(session_id: str, query: str, limit: int = 3) -> str:
    """Return this session's stored facts that best match the query words."""
    with closing(_db()) as conn:
        rows = conn.execute(
            "SELECT content FROM memory WHERE session_id = ? ORDER BY id DESC", (session_id,)
        ).fetchall()
    words = {w for w in query.lower().split() if len(w) > 2}
    scored = [(sum(w in r[0].lower() for w in words), r[0]) for r in rows]
    hits = [text for score, text in sorted(scored, key=lambda s: -s[0]) if score]
    return "\n".join(hits[:limit]) or "No matching memory."


if __name__ == "__main__":
    mcp.run()
