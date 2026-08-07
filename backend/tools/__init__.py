from tools.registry import ToolRegistry

from tools.calculator import CalculatorTool
from tools.time_tool import TimeTool

registry = ToolRegistry()

registry.register(CalculatorTool())
registry.register(TimeTool())