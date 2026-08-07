class MCPClient:

    def __init__(self):
        self.connected = False

    def connect(self):
        """
        This will later connect to the FastMCP server.
        """
        self.connected = True

    def status(self):
        return {
            "connected": self.connected
        }