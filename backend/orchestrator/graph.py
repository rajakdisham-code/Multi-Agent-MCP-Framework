from langgraph.graph import StateGraph, END

from orchestrator.state import AgentState
from agents import registry


planner = registry.get("Planner Agent")
research = registry.get("Research Agent")


def planner_node(state: AgentState):

    plan = planner.execute(state["user_input"])

    return {
        "plan": plan
    }


def research_node(state: AgentState):

    answer = research.execute(state["user_input"])

    return {
        "answer": answer
    }


workflow = StateGraph(AgentState)

workflow.add_node("planner", planner_node)
workflow.add_node("research", research_node)

workflow.set_entry_point("planner")

workflow.add_edge("planner", "research")

workflow.add_edge("research", END)

graph = workflow.compile()