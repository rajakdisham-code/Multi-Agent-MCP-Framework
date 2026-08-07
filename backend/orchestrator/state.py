from typing import TypedDict, List, Dict, Any


class AgentState(TypedDict):
    user_input: str
    plan: List[Dict[str, Any]]
    answer: str