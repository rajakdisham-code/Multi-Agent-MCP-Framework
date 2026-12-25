class AgentMemory:
    """Execution records for the dashboard, kept separately per session."""

    def __init__(self):
        self.history = {}

    def add(self, item, session_id="default"):
        self.history.setdefault(session_id, []).append(item)

    def get_history(self, session_id="default"):
        return self.history.get(session_id, [])

    def clear(self, session_id="default"):
        self.history.pop(session_id, None)
