"""Lọc DOM theo bốn chế độ, ghi lý do chọn nút và theo dõi ngân sách token."""

from typing import Any, Dict, List, Optional, Set, Tuple

from ..browser.models import DOMNode, DOMSnapshot
from ..browser.target_mapper import TargetObjectMapper
from .models import PrunedDOMResult, PrunedNode
from .tokenizer import DOMTokenizer


class DOMPruner:
    """Xếp hạng các phần tử quan sát theo chế độ lọc và ngân sách được cấp."""

    VALID_MODES = {"full", "tag_filter", "task_only", "task_condition"}

    def __init__(self, target_mapper: Optional[TargetObjectMapper] = None, *, token_counter=None, tokenizer_name=None):
        """Khởi tạo ánh xạ đích và bộ đếm token dùng cho phép thử."""
        self.target_mapper = target_mapper or TargetObjectMapper()
        self.token_counter = token_counter or DOMTokenizer.count_tokens
        self.tokenizer_name = tokenizer_name or "regex_estimate"

    def prune(
        self,
        snapshot: DOMSnapshot,
        mode: str = "task_condition",
        step: Optional[Dict[str, Any]] = None,
        conditions: Optional[List[Dict[str, Any]]] = None,
        token_budget: Optional[int] = None,
    ) -> PrunedDOMResult:
        """Chọn cách lọc ảnh chụp DOM và trả tập nút theo ngân sách tùy chọn."""
        if mode not in self.VALID_MODES:
            raise ValueError(f"Invalid mode '{mode}'. Expected one of {self.VALID_MODES}")

        if mode == "full":
            return self._prune_full(snapshot, token_budget)
        elif mode == "tag_filter":
            return self._prune_tag_filter(snapshot, token_budget)
        elif mode == "task_only":
            return self._prune_task_only(snapshot, step, token_budget)
        elif mode == "task_condition":
            return self._prune_task_condition(snapshot, step, conditions, token_budget)

    def _calculate_node_token(self, node: DOMNode) -> int:
        """Đếm chi phí riêng của một nút để ghi số liệu theo phần tử."""
        line = node.format_line()
        return self.token_counter(line)

    def _prune_full(self, snapshot: DOMSnapshot, budget: Optional[int]) -> PrunedDOMResult:
        """Đưa mọi nút quan sát vào danh sách ứng viên theo thứ tự DOM."""
        pruned_nodes: List[PrunedNode] = []
        for node in snapshot.nodes:
            cost = self._calculate_node_token(node)
            pruned_nodes.append(PrunedNode(node=node, reason="full_snapshot", token_cost=cost))

        return self._apply_budget_and_build(
            observation_id=snapshot.observation_id,
            mode="full",
            pruned_nodes=pruned_nodes,
            budget=budget,
        )

    def _prune_tag_filter(self, snapshot: DOMSnapshot, budget: Optional[int]) -> PrunedDOMResult:
        """Chọn phần tử tương tác, tiêu đề, nhãn và văn bản ngắn."""
        pruned_nodes: List[PrunedNode] = []
        for node in snapshot.nodes:
            if node.is_interactive:
                cost = self._calculate_node_token(node)
                pruned_nodes.append(PrunedNode(node=node, reason="tag_interactive", token_cost=cost))
            elif node.role in ("heading", "label") or (node.tag.startswith("h") and len(node.tag) == 2):
                cost = self._calculate_node_token(node)
                pruned_nodes.append(PrunedNode(node=node, reason="tag_text", token_cost=cost))
            elif node.text and len(node.text) <= 100 and node.role == "text":
                cost = self._calculate_node_token(node)
                pruned_nodes.append(PrunedNode(node=node, reason="tag_text", token_cost=cost))

        return self._apply_budget_and_build(
            observation_id=snapshot.observation_id,
            mode="tag_filter",
            pruned_nodes=pruned_nodes,
            budget=budget,
        )

    def _prune_task_only(
        self,
        snapshot: DOMSnapshot,
        step: Optional[Dict[str, Any]],
        budget: Optional[int],
    ) -> PrunedDOMResult:
        """Xếp ưu tiên đích tác vụ và ngữ cảnh thao tác mà không đọc điều kiện Oracle."""
        step = step or {}
        target_spec = step.get("target", {})
        entity = target_spec.get("entity", "").lower()
        role = target_spec.get("role", "").lower()
        name = target_spec.get("name", "").lower()
        scope = target_spec.get("scope", "").lower()

        action_target_nodes: List[DOMNode] = []
        action_label_nodes: List[DOMNode] = []
        other_candidates: List[DOMNode] = []

        for node in snapshot.nodes:
            node_role = (node.role or "").lower()
            node_name = (node.name or "").lower()
            node_scope = (node.scope or "").lower()
            node_text = (node.text or "").lower()

            is_target_role = not role or (node_role == role)
            is_target_name = not name or (name in node_name or name in node_text)
            matches_scope_or_entity = (
                (scope and scope in node_scope)
                or (entity and (entity in node_scope or entity in node_text or entity in node.attributes.get("data-entity", "").lower()))
            )

            if is_target_role and is_target_name and (matches_scope_or_entity or not (scope or entity)):
                action_target_nodes.append(node)
                continue

            if matches_scope_or_entity and (node.role in ("heading", "label", "text") or entity in node_text):
                action_label_nodes.append(node)
                continue

            if node.is_interactive:
                other_candidates.append(node)

        pruned_nodes: List[PrunedNode] = []
        seen_ids = set()

        for n in action_target_nodes:
            if n.node_id not in seen_ids:
                pruned_nodes.append(PrunedNode(node=n, reason="action_target", token_cost=self._calculate_node_token(n)))
                seen_ids.add(n.node_id)

        for n in action_label_nodes:
            if n.node_id not in seen_ids:
                pruned_nodes.append(PrunedNode(node=n, reason="action_label", token_cost=self._calculate_node_token(n)))
                seen_ids.add(n.node_id)

        for n in other_candidates:
            if n.node_id not in seen_ids:
                pruned_nodes.append(PrunedNode(node=n, reason="interactive_candidate", token_cost=self._calculate_node_token(n)))
                seen_ids.add(n.node_id)

        return self._apply_budget_and_build(
            observation_id=snapshot.observation_id,
            mode="task_only",
            pruned_nodes=pruned_nodes,
            budget=budget,
        )

    def _prune_task_condition(
        self,
        snapshot: DOMSnapshot,
        step: Optional[Dict[str, Any]],
        conditions: Optional[List[Dict[str, Any]]],
        budget: Optional[int],
    ) -> PrunedDOMResult:
        """Ưu tiên đích thao tác và bằng chứng Oracle trong cụm bằng chứng tối thiểu."""
        step = step or {}
        target_spec = step.get("target", {})
        entity = target_spec.get("entity", "").lower()
        role = target_spec.get("role", "").lower()
        name = target_spec.get("name", "").lower()
        scope = target_spec.get("scope", "").lower()

        check_spec = step.get("check", {})
        check_ref = check_spec.get("ref", {})
        check_scope = check_ref.get("scope", "").lower()
        check_entity = check_ref.get("entity", "").lower()
        check_field = check_ref.get("field", "").lower()
        check_landmark = (check_spec.get("landmark") or "").lower()

        # Dùng cả định danh bằng chứng khai báo và tham chiếu phạm vi của ca.
        condition_target_objects = set()
        if conditions:
            for cond in conditions:
                if "target_object" in cond:
                    condition_target_objects.add(cond["target_object"].lower())

        # Đổi tham chiếu cấu trúc sang định danh dùng trên nút DOM nếu có ánh xạ.
        if check_scope and check_entity and check_field:
            ref_target = self.target_mapper.find_target_object_by_ref(check_scope, check_entity, check_field)
            if ref_target:
                condition_target_objects.add(ref_target.lower())

        action_target_nodes: List[DOMNode] = []
        action_label_nodes: List[DOMNode] = []
        condition_evidence_nodes: List[DOMNode] = []
        container_context_nodes: List[DOMNode] = []
        other_candidates: List[DOMNode] = []

        for node in snapshot.nodes:
            node_role = (node.role or "").lower()
            node_name = (node.name or "").lower()
            node_scope = (node.scope or "").lower()
            node_text = (node.text or "").lower()
            node_target_obj = (node.target_object or "").lower()
            node_selector = (node.selector or "").lower()
            node_testid = (node.attributes.get("data-testid") or "").lower()

            # Ưu tiên đích thao tác khi một nút phù hợp nhiều vai trò.
            is_target_role = not role or (node_role == role)
            is_target_name = not name or (name in node_name or name in node_text)
            matches_scope_or_entity = (
                (scope and scope in node_scope)
                or (entity and (entity in node_scope or entity in node_text or entity in node.attributes.get("data-entity", "").lower()))
            )

            if is_target_role and is_target_name and (matches_scope_or_entity or not (scope or entity)):
                action_target_nodes.append(node)
                continue

            # Sau đích thao tác, xét nút cần cho điều kiện Oracle.
            is_evidence = False

            # So khớp định danh bằng chứng trực tiếp trước.
            if node_target_obj and node_target_obj in condition_target_objects:
                is_evidence = True
            elif node_testid and node_testid in condition_target_objects:
                is_evidence = True

            # So khớp selector khi chưa khớp định danh bằng chứng.
            if not is_evidence and condition_target_objects:
                for target_obj in condition_target_objects:
                    mapped_sel = self.target_mapper.get_selector(target_obj)
                    if mapped_sel and (mapped_sel.lower() == node_selector or mapped_sel.lower() in node_selector):
                        is_evidence = True
                        break

            # Dựa vào phạm vi, thực thể và trường nếu selector không đủ thông tin.
            if not is_evidence and (check_scope or check_entity or check_field):
                in_check_scope = not check_scope or (check_scope in node_scope or check_scope in node_text)
                in_check_entity = not check_entity or (check_entity in node_scope or check_entity in node_text)
                if in_check_scope and in_check_entity:
                    # Trường số lượng có thể chỉ chứa chữ số hoặc được định danh bằng thuộc tính.
                    if check_field in ("số lượng", "quantity"):
                        if "item-qty" in node.attributes.get("class", "") or "qty" in node.attributes.get("id", "") or (node.role == "text" and node_text.isdigit()):
                            is_evidence = True
                    elif check_field in node_text or check_field in node_name:
                        is_evidence = True

            # Mốc quan sát có thể xuất hiện trong tên hoặc văn bản nút.
            if not is_evidence and check_landmark and (check_landmark in node_text or check_landmark in node_name):
                is_evidence = True

            if is_evidence:
                condition_evidence_nodes.append(node)
                continue

            if matches_scope_or_entity and (node.role in ("heading", "label", "text") or entity in node_text):
                action_label_nodes.append(node)
                continue

            if check_scope and check_scope in node_scope and (node.role in ("heading", "text", "row")):
                container_context_nodes.append(node)
                continue

            if node.is_interactive:
                other_candidates.append(node)

        # Giữ thứ tự ưu tiên: cụm tối thiểu, nhãn, ngữ cảnh vùng chứa, ứng viên khác.
        # Mỗi mã nút chỉ xuất hiện ở nhóm có ưu tiên cao nhất.
        pruned_nodes: List[PrunedNode] = []
        seen_ids = set()

        for n in action_target_nodes:
            if n.node_id not in seen_ids:
                pruned_nodes.append(PrunedNode(node=n, reason="action_target", token_cost=self._calculate_node_token(n)))
                seen_ids.add(n.node_id)

        for n in condition_evidence_nodes:
            if n.node_id not in seen_ids:
                pruned_nodes.append(PrunedNode(node=n, reason="condition_evidence", token_cost=self._calculate_node_token(n)))
                seen_ids.add(n.node_id)

        for n in action_label_nodes:
            if n.node_id not in seen_ids:
                pruned_nodes.append(PrunedNode(node=n, reason="action_label", token_cost=self._calculate_node_token(n)))
                seen_ids.add(n.node_id)

        for n in container_context_nodes:
            if n.node_id not in seen_ids:
                pruned_nodes.append(PrunedNode(node=n, reason="container_context", token_cost=self._calculate_node_token(n)))
                seen_ids.add(n.node_id)

        for n in other_candidates:
            if n.node_id not in seen_ids:
                pruned_nodes.append(PrunedNode(node=n, reason="interactive_candidate", token_cost=self._calculate_node_token(n)))
                seen_ids.add(n.node_id)

        return self._apply_budget_and_build(
            observation_id=snapshot.observation_id,
            mode="task_condition",
            pruned_nodes=pruned_nodes,
            budget=budget,
        )

    def _apply_budget_and_build(
        self,
        observation_id: str,
        mode: str,
        pruned_nodes: List[PrunedNode],
        budget: Optional[int],
    ) -> PrunedDOMResult:
        """Trả DOM đã tuần tự hóa với giới hạn trên chuỗi được gửi thực tế."""
        lines = [f"# Observation: {observation_id}"]
        if budget is not None and self.token_counter(lines[0]) > budget:
            raise ValueError("DOM token budget too small for observation header")

        retained: List[PrunedNode] = []
        budget_exceeded = False
        for pnode in pruned_nodes:
            lines.append(pnode.node.format_line())
            # Bộ đếm tùy chọn có thể đếm khác theo ngữ cảnh, nên kiểm tra cả chuỗi.
            if budget is not None and self.token_counter("\n".join(lines)) > budget:
                lines.pop()
                budget_exceeded = True
                break
            retained.append(pnode)
        serialized = "\n".join(lines)
        return PrunedDOMResult(
            observation_id=observation_id, mode=mode, nodes=retained,
            token_count=self.token_counter(serialized), token_budget=budget, tokenizer_name=self.tokenizer_name,
            budget_exceeded=budget_exceeded, serialized_text=serialized,
        )
