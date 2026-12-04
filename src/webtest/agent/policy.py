"""Hợp đồng ra quyết định dùng chung cho các Agent."""

from typing import Protocol


class Agent(Protocol):
    """Nhận quan sát và ngữ cảnh công khai để chọn một quyết định."""

    def decide(self, observation: dict, context: dict) -> dict:
        """Trả một quyết định theo quan sát hiện tại và ngân sách còn lại."""
        ...
