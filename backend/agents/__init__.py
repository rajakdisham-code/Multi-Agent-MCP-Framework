from agents.registry import AgentRegistry

from agents.research_agent import ResearchAgent
from agents.planner_agent import PlannerAgent

from agents.math_agent import MathAgent
from agents.coding_agent import CodingAgent
from agents.reviewer_agent import ReviewerAgent


registry = AgentRegistry()

registry.register(ResearchAgent())
registry.register(PlannerAgent())

registry.register(MathAgent())
registry.register(CodingAgent())
registry.register(ReviewerAgent())