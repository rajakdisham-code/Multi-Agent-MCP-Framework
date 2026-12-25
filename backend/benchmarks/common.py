"""Shared helpers: token tracking for the real Gemini client, and result files."""
import json
import threading
import time
from pathlib import Path

from langchain_core.callbacks import BaseCallbackHandler

RESULTS = Path(__file__).parent / "results"


class Tracker(BaseCallbackHandler):
    """Records provider-reported usage for every LLM call and paces requests."""

    def __init__(self, delay):
        self.delay, self.lock = delay, threading.Lock()
        self.reset()

    def reset(self):
        self.usage = {"calls": 0, "input": 0, "output": 0, "reasoning": 0, "total": 0}
        self.errors = []

    def on_chat_model_start(self, *args, **kwargs):
        with self.lock:
            time.sleep(self.delay)

    def on_llm_end(self, response, **kwargs):
        u = response.generations[0][0].message.usage_metadata
        if not u:
            self.errors.append("missing usage metadata")
            return
        with self.lock:
            self.usage["calls"] += 1
            self.usage["input"] += u["input_tokens"]
            self.usage["output"] += u["output_tokens"]  # includes reasoning
            self.usage["reasoning"] += (u.get("output_token_details") or {}).get("reasoning", 0)
            self.usage["total"] += u["total_tokens"]

    def on_llm_error(self, error, **kwargs):
        self.errors.append(type(error).__name__)


def track(delay):
    from config.settings import MODEL_NAME
    from llm.gemini import llm

    tracker = Tracker(delay)
    tracker.model = MODEL_NAME
    llm.callbacks = [tracker]
    print("Model:", MODEL_NAME)
    return tracker


def load(name):
    path = RESULTS / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def save(name, data):
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / name).write_text(json.dumps(data, indent=2), encoding="utf-8")
