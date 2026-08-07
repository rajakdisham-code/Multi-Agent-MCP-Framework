from agents.base_agent import BaseAgent


class CodingAgent(BaseAgent):

    def __init__(self):

        super().__init__(
            name="Coding Agent",
            description="Writes software and code."
        )

    def execute(self, task):

        prompt = f"""
You are an expert software engineer.

Task:

{task}

Return code with explanation.
"""

        response = self.llm.invoke(prompt)

        if isinstance(response.content, list):
            return response.content[0]["text"]

        return response.content