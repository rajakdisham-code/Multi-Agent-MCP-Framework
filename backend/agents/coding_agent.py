from agents.base_agent import BaseAgent, text_of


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

        return text_of(response.content)