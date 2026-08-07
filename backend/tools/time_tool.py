from datetime import datetime

from tools.base_tool import BaseTool


class TimeTool(BaseTool):

    def __init__(self):
        super().__init__(
            "time",
            "Returns current system time."
        )

    def execute(self):

        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")