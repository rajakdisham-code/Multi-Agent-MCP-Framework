import json
from typing import List, Literal

from pydantic import BaseModel, TypeAdapter

from agents.base_agent import BaseAgent, text_of


class PlanStep(BaseModel):
    id: int
    agent: Literal["Research Agent", "Coding Agent", "Math Agent", "Reviewer Agent"]
    tool: Literal["none", "calculator", "time", "search", "memory_store", "memory_search"] = "none"
    task: str
    input: str = ""
    depends_on: List[int] = []


def parse_plan(text):
    """Validate planner output. Dependencies must point to earlier steps, so no cycles."""
    text = text.replace("```json", "").replace("```", "").strip()
    steps = TypeAdapter(List[PlanStep]).validate_python(json.loads(text))
    seen = set()
    for step in steps:
        if step.id in seen or not set(step.depends_on) <= seen:
            raise ValueError("Invalid step ids or dependencies")
        seen.add(step.id)
    if not steps:
        raise ValueError("Empty plan")
    return [step.model_dump() for step in steps]


PROMPT = """You are an AI task planner. Return ONLY a JSON array of steps.
Each step: {{"id": int, "agent": str, "tool": str, "task": str, "input": str, "depends_on": [int]}}

Agents: Research Agent (facts, explanations), Coding Agent (writes code),
Math Agent (arithmetic, maths), Reviewer Agent (checks earlier work or given work).

Tools and their "input":
- none: ""
- calculator: a bare arithmetic expression, e.g. "12.5 * 4"
- time: ""
- search: a short Wikipedia search query, for lookups
- memory_store: the fact the user asks to remember
- memory_search: what to recall from earlier in this session

Use the fewest steps that satisfy the request.
Add a Reviewer Agent step only if the user asks for a review or check.
If the user asks to check or review something they gave, use the Reviewer Agent alone.
If the answer is already in "Conversation so far", do not use memory_search.

Use depends_on (ids of earlier steps) whenever a step needs another step's output.
Keep the user's wording and constraints in each task.

Example, "Research binary search, then implement it":
[{{"id":1,"agent":"Research Agent","tool":"none","task":"Explain how binary search works","input":"","depends_on":[]}},
{{"id":2,"agent":"Coding Agent","tool":"none","task":"Implement binary search in Python","input":"","depends_on":[1]}}]

User request:
{task}
"""


class PlannerAgent(BaseAgent):

    def __init__(self):

        super().__init__(
            name="Planner Agent",
            description="Breaks user goals into executable tasks."
        )

    def execute(self, task: str):

        prompt = PROMPT.format(task=task)

        for _ in range(2):
            response = self.llm.invoke(prompt)
            content = text_of(response.content)
            try:
                return parse_plan(content)
            except ValueError:  # includes JSON and Pydantic errors
                continue

        return [PlanStep(id=1, agent="Research Agent", task=task).model_dump()]
