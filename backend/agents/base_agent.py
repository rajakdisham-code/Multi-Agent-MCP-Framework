from abc import ABC, abstractmethod
from llm.gemini import llm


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