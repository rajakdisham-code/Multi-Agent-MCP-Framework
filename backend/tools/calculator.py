from tools.base_tool import BaseTool


class CalculatorTool(BaseTool):

    def __init__(self):
        super().__init__(
            "calculator",
            "Perform mathematical calculations."
        )

    def execute(self, a, b, operation):

        if operation == "add":
            return a + b

        if operation == "subtract":
            return a - b

        if operation == "multiply":
            return a * b

        if operation == "divide":
            return a / b if b != 0 else 0

        raise ValueError("Unsupported operation")