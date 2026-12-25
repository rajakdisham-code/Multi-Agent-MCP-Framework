from agents.base_agent import BaseAgent, text_of


class MathAgent(BaseAgent):

    def __init__(self):

        super().__init__(
            name="Math Agent",
            description="Handles mathematical reasoning."
        )

    def execute(self, task):

        prompt = f"""
You are an expert mathematician.

Solve:

{task}

Give only the answer with short explanation.
"""

        response = self.llm.invoke(prompt)

        return text_of(response.content)