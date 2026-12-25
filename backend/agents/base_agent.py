from abc import ABC, abstractmethod
from llm.gemini import llm


def text_of(content):
    """Join every text block. Reading only the first one truncates answers."""
    if isinstance(content, str):
        return content
    return "".join(b if isinstance(b, str) else b.get("text", "") for b in content)


class BaseAgent(ABC):
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
        self.llm = llm

    @abstractmethod
    def execute(self, task: str):
        pass

    def info(self):
        return {
            "name": self.name,
            "description": self.description,
        }