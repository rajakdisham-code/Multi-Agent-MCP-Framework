"""Per-session conversation history stored in SQLite.

mode="full"   : every past turn is replayed (benchmark baseline)
mode="window" : last `window` turns verbatim, older turns folded into a summary
mode="trim"   : (default) all user messages and the latest answer whole, older answers cut to 200 chars
"""
import sqlite3
import threading
from contextlib import closing
from pathlib import Path

SUMMARY_PROMPT = """Update the running summary of a conversation in at most 120 words.
Keep names, numbers, decisions and user preferences.

Current summary:
{summary}

Older turn to add:
User: {user}
Assistant: {answer}
"""


def llm_summarize(summary, user, answer):
    from llm.gemini import llm

    content = llm.invoke(SUMMARY_PROMPT.format(summary=summary or "(none)", user=user, answer=answer)).content
    if isinstance(content, list):
        content = "".join(b.get("text", "") for b in content if isinstance(b, dict))
    return content.strip()


class ConversationMemory:

    def __init__(self, db_path=Path(__file__).parent.parent / "memory.db",
                 mode="trim", window=3, summarize=llm_summarize):
        self.db_path, self.mode, self.window, self.summarize = str(db_path), mode, window, summarize
        self.lock = threading.Lock()
        with closing(self._db()) as conn, conn:
            conn.execute("CREATE TABLE IF NOT EXISTS turns "
                         "(id INTEGER PRIMARY KEY, session_id TEXT, user TEXT, answer TEXT)")
            conn.execute("CREATE TABLE IF NOT EXISTS summaries "
                         "(session_id TEXT PRIMARY KEY, summary TEXT, upto INTEGER)")

    def _db(self):
        return sqlite3.connect(self.db_path, timeout=10)

    def _load(self, conn, session_id):
        row = conn.execute("SELECT summary, upto FROM summaries WHERE session_id = ?",
                           (session_id,)).fetchone()
        summary, upto = row or ("", 0)
        turns = conn.execute("SELECT id, user, answer FROM turns WHERE session_id = ? AND id > ? ORDER BY id",
                             (session_id, upto)).fetchall()
        return summary, turns

    def context(self, session_id):
        with closing(self._db()) as conn:
            summary, turns = self._load(conn, session_id)
        if self.mode == "trim":  # older answers are cut short; user messages stay whole
            turns = [(i, u, a if n == len(turns) - 1 or len(a) <= 200 else a[:200] + " ...")
                     for n, (i, u, a) in enumerate(turns)]
        parts = [f"Summary of earlier conversation: {summary}"] if summary else []
        parts += [f"User: {user}\nAssistant: {answer}" for _, user, answer in turns]
        return "\n\n".join(parts)

    def add_turn(self, session_id, user, answer):
        with self.lock, closing(self._db()) as conn:
            with conn:
                conn.execute("INSERT INTO turns (session_id, user, answer) VALUES (?, ?, ?)",
                             (session_id, user, answer))
            if self.mode != "window":
                return
            summary, turns = self._load(conn, session_id)
            for turn_id, old_user, old_answer in turns[:max(0, len(turns) - self.window)]:
                summary = self.summarize(summary, old_user, old_answer)  # on failure the turn stays verbatim
                with conn:
                    conn.execute("INSERT OR REPLACE INTO summaries VALUES (?, ?, ?)",
                                 (session_id, summary, turn_id))

    def clear(self, session_id):
        with closing(self._db()) as conn, conn:
            conn.execute("DELETE FROM turns WHERE session_id = ?", (session_id,))
            conn.execute("DELETE FROM summaries WHERE session_id = ?", (session_id,))
