from typing import List, Dict

class ConversationMemory:
    def __init__(self, max_turns: int = 10):
        self.history: List[Dict[str, str]] = []
        self.max_turns = max_turns

    def add_turn(self, role: str, content: str):
        self.history.append({"role": role, "content": content})
        if len(self.history) > self.max_turns * 2: # Keep last N turns (User+Agent pairs)
            self.history = self.history[-(self.max_turns * 2):]

    def get_history(self) -> List[Dict[str, str]]:
        return self.history

    def get_recent_user_query(self) -> str:
        """Returns the last user query."""
        for msg in reversed(self.history):
            if msg["role"] == "user":
                return msg["content"]
        return ""
