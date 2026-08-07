from datetime import datetime

from fastmcp import FastMCP


# Create MCP Server
mcp = FastMCP("Multi-Agent MCP Server")


@mcp.tool
def calculator(a: float, b: float, operation: str) -> float:
    """
    Perform basic arithmetic operations.
    """

    operation = operation.lower()

    if operation == "add":
        return a + b

    if operation == "subtract":
        return a - b

    if operation == "multiply":
        return a * b

    if operation == "divide":
        if b == 0:
            return 0
        return a / b

    raise ValueError(f"Unsupported operation: {operation}")


@mcp.tool
def current_time() -> str:
    """
    Returns the current date and time.
    """
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


if __name__ == "__main__":
    print("Starting Multi-Agent MCP Server...")
    mcp.run()