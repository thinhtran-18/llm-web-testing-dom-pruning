"""Agent có kịch bản để kiểm tra đường đi của runner."""

from collections.abc import Callable, Iterable


class ScriptedAgent:
    """Phát lần lượt các quyết định cố định hoặc tạo theo quan sát hiện tại."""

    def __init__(self, decisions: Iterable[dict | Callable[[dict, dict], dict]]):
        """Tạo bộ lặp cho kịch bản của một lượt chạy."""
        self._decisions = iter(decisions)

    def decide(self, observation: dict, context: dict) -> dict:
        """Trả mục tiếp theo hoặc báo dừng khi kịch bản kết thúc."""
        decision = next(self._decisions, {"kind": "blocked", "reason": "script_exhausted"})
        if callable(decision):
            return decision(observation, context)
        return decision
