import json

from agents.base_agent import BaseAgent


class PlannerAgent(BaseAgent):

    def __init__(self):

        super().__init__(
            name="Planner Agent",
            description="Breaks user goals into executable tasks."
        )

    def execute(self, task: str):

        prompt = f"""
You are an AI Task Planner.

Analyze the user's request and return ONLY valid JSON.

Rules:

- Return a JSON array.
- Each object must contain:
    - agent
    - tool
    - task

Available Agents:
- Research Agent
- Coding Agent
- Math Agent
- Reviewer Agent

Available Tools:
- calculator
- time
- none

Examples

User:
What is the current time?

Output:
[
    {{
        "agent": "Research Agent",
        "tool": "time",
        "task": "Get current system time"
    }}
]

User:
What is 45 + 98?

Output:
[
    {{
        "agent": "Math Agent",
        "tool": "calculator",
        "task": "Calculate 45 + 98"
    }}
]

User:
Write Python code for Binary Search.

Output:
[
    {{
        "agent": "Coding Agent",
        "tool": "none",
        "task": "Write Python code for Binary Search"
    }}
]

User:
Review this Python code.

Output:
[
    {{
        "agent": "Reviewer Agent",
        "tool": "none",
        "task": "Review this Python code"
    }}
]

User:
Explain LangGraph.

Output:
[
    {{
        "agent": "Research Agent",
        "tool": "none",
        "task": "Explain LangGraph"
    }}
]

User:
Research LangGraph and then write a simple Python example.

Output:
[
    {{
        "agent": "Research Agent",
        "tool": "none",
        "task": "Research LangGraph"
    }},
    {{
        "agent": "Coding Agent",
        "tool": "none",
        "task": "Write a simple LangGraph example in Python"
    }}
]

User Request:

{task}

Return ONLY valid JSON.
"""

        response = self.llm.invoke(prompt)

        if isinstance(response.content, list):
            text = response.content[0]["text"]
        else:
            text = response.content

        # Remove Markdown formatting if Gemini returns it
        text = (
            text.replace("```json", "")
                .replace("```", "")
                .strip()
        )

        return json.loads(text)