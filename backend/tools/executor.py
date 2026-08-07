from tools import registry


class ToolExecutor:

    def execute(self, tool_name: str, **kwargs):

        tool = registry.get(tool_name)

        if tool is None:
            raise ValueError(f"Tool '{tool_name}' not found.")

        return tool.execute(**kwargs)