"""Mô hình kết quả lọc DOM, lý do giữ nút và chi phí token."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..browser.models import DOMNode


@dataclass
class PrunedNode:
    """Nút DOM được giữ lại cùng lý do chọn và chi phí token."""
    node: DOMNode
    reason: str  # e.g., 'action_target', 'action_label', 'condition_evidence', 'container_context', 'tag_interactive', 'full_snapshot'
    token_cost: int = 0

    @property
    def node_id(self) -> str:
        """Trả ID của nút trong ảnh chụp."""
        return self.node.node_id

    @property
    def role(self) -> str:
        """Trả vai trò mà bộ thu DOM quan sát được."""
        return self.node.role

    @property
    def name(self) -> str:
        """Trả tên hoặc nhãn định vị của nút."""
        return self.node.name

    @property
    def text(self) -> str:
        """Trả văn bản quan sát được của nút."""
        return self.node.text

    @property
    def selector(self) -> str:
        """Trả CSS selector gốc dùng khi tái định vị."""
        return self.node.selector

    @property
    def scope(self) -> Optional[str]:
        """Trả ngữ cảnh vùng chứa dùng để phân biệt các nhãn trùng."""
        return self.node.scope

    @property
    def target_object(self) -> Optional[str]:
        """Trả tên bằng chứng nghiệp vụ nếu nút đã được ánh xạ."""
        return self.node.target_object

    def format_line(self) -> str:
        """Tuần tự hóa một nút kèm lý do được giữ."""
        base = self.node.format_line()
        return f"{base} [reason={self.reason}]"


@dataclass
class PrunedDOMResult:
    """Kết quả lọc gồm biểu diễn DOM, ngân sách và tập mã đích để đối soát."""
    observation_id: str
    mode: str
    nodes: List[PrunedNode] = field(default_factory=list)
    token_count: int = 0
    token_budget: Optional[int] = None
    budget_exceeded: bool = False
    serialized_text: str = ""
    tokenizer_name: str = "regex_estimate"

    @property
    def kept_node_ids(self) -> List[str]:
        """Trả danh sách ID các nút được giữ theo thứ tự đã xếp hạng."""
        return [p.node.node_id for p in self.nodes]

    @property
    def kept_selectors(self) -> List[str]:
        """Trả CSS selector của các nút được giữ."""
        return [p.node.selector for p in self.nodes]

    @property
    def reasons(self) -> Dict[str, str]:
        """Tra lý do chọn theo mã nút."""
        return {p.node.node_id: p.reason for p in self.nodes}

    @property
    def pruned_dom_targets(self) -> List[str]:
        """Gom định danh nghiệp vụ, selector, ID, phạm vi và nhãn để Oracle tra cứu.

        Tập định danh không đủ để xác nhận bằng chứng trước và sau cùng nguồn.
        """
        targets = set()
        for p in self.nodes:
            targets.add(p.node.node_id)
            targets.add(p.node.selector)
            if p.node.target_object:
                targets.add(p.node.target_object)
            if p.node.scope:
                targets.add(p.node.scope)
                if p.node.name:
                    targets.add(f"{p.node.scope}:{p.node.name}")
            if p.node.attributes.get("data-testid"):
                targets.add(p.node.attributes["data-testid"])
        return sorted(list(targets))

    def to_text(self) -> str:
        """Trả văn bản DOM gọn, dùng lại chuỗi đã tính khi có sẵn."""
        if self.serialized_text:
            return self.serialized_text
        lines = [f"# Observation: {self.observation_id}"]
        for p in self.nodes:
            lines.append(p.node.format_line())
        self.serialized_text = "\n".join(lines)
        return self.serialized_text

    def to_dict(self) -> Dict[str, Any]:
        """Tuần tự hóa kết quả cùng lý do giữ, chuỗi DOM và siêu dữ liệu đo."""
        return {
            "observation_id": self.observation_id,
            "mode": self.mode,
            "token_count": self.token_count,
            "tokenizer_name": self.tokenizer_name,
            "token_budget": self.token_budget,
            "budget_exceeded": self.budget_exceeded,
            "kept_node_ids": self.kept_node_ids,
            "reasons": self.reasons,
            "nodes": [
                {
                    "node_id": p.node.node_id,
                    "reason": p.reason,
                    "token_cost": p.token_cost,
                    "line": p.node.format_line(),
                    "selector": p.node.selector,
                    "target_object": p.node.target_object,
                }
                for p in self.nodes
            ],
            "serialized_text": self.to_text(),
        }

