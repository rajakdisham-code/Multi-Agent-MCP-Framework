from agents.base_agent import BaseAgent, text_of


class ReviewerAgent(BaseAgent):

    def __init__(self):

        super().__init__(
            name="Reviewer Agent",
            description="Reviews outputs."
        )

    def execute(self, task):

        prompt = f"""
Review the following work.

{task}
"""

        response = self.llm.invoke(prompt)

        return text_of(response.content)