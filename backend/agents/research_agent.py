from agents.base_agent import BaseAgent, text_of
from tools.executor import ToolExecutor


class ResearchAgent(BaseAgent):

    def __init__(self):

        super().__init__(
            name="Research Agent",
            description="Performs research and answers factual questions."
        )

        self.tool_executor = ToolExecutor()

    def execute(self, task: str):

        prompt = f"""
    You are an expert research assistant.

    Task:

    {task}

    Provide a concise answer.
    """

        response = self.llm.invoke(prompt)

        return text_of(response.content)