"""Nối lựa chọn của Huy với snapshot và bằng chứng công khai bước 6.

Đếm byte UTF-8 là hạn bảo thủ cục bộ, không gọi đó là số token Gemini.
Khi có counter thật, lưu kết quả count_tokens cho cùng chuỗi DOM JSON.
"""

from copy import deepcopy
import json
import hashlib
import time
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

from ..browser.models import DOMNode, DOMSnapshot
from .pruner import DOMPruner
from ..agent.llm import _public_observation, AgentError
from ..runner.security import redact

NODE_FIELDS = {'target_id', 'tag', 'role', 'name', 'scope', 'value', 'actions',
               'href', 'target_object', 'present', 'options', 'visible', 'proof', 'source_observation_id'}


def serialize_dom(observation: dict) -> str:
    """Tuần tự hóa đúng nodes và evidence mà Agent/Oracle được cấp."""
    return json.dumps({'nodes': observation['nodes'], 'evidence': observation['evidence']},
                      ensure_ascii=False, separators=(',', ':'), sort_keys=True)


def public_url(url: str) -> str:
    """Loại token và bí mật khỏi URL công khai trước khi đưa vào prompt."""
    parts = urlsplit(url)
    safe = [(k, v) for k, v in parse_qsl(parts.query)
            if k.lower() in {'next', 'q', 'category', 'locale', 'page', 'sort'}]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(safe), ''))


def evidence_from_nodes(nodes: list[dict]) -> dict:
    """Chỉ tạo bằng chứng có nguồn duy nhất trong tập nút được giữ."""
    evidence = {}
    # Nếu nhiều nút mang cùng một đích, không tùy ý dùng nút cuối làm chứng cứ.
    ambiguous = set()
    for node in nodes:
        target = node.get('target_object')
        if not target:
            continue
        if target in evidence:
            ambiguous.add(target)
        evidence[target] = {'present': node.get('present', True),
                            'source_id': node['target_id']}
        for field in ('visible', 'proof', 'source_observation_id'):
            if field in node:
                evidence[target][field] = deepcopy(node[field])
        if node.get('value') is not None:
            evidence[target]['value'] = node['value']
    return {k: v for k, v in evidence.items() if k not in ambiguous}


class SnapshotPruner:
    """Chọn nút có giới hạn, giữ cùng định dạng và cách đếm cho A/B và mốc tham chiếu."""

    VALID_MODES = {'integration', 'full', 'tag_filter', 'task_only', 'task_condition'}

    def __init__(self, mode: str = 'integration', token_budget: int = 6000, counter=None, model_token_budget=None,
                 secrets=(), *, strict_full_budget: bool = False):
        """Đặt chế độ nối thử, tham chiếu (full/tag_filter) hoặc A/B và bộ đếm token thật tùy chọn."""
        if mode not in self.VALID_MODES or token_budget < 1:
            raise ValueError('invalid_pruner_config')
        self.mode = mode
        self.token_budget = token_budget
        self.byte_budget = token_budget  # Tên cũ được giữ cho các lệnh và test bước 6.
        self.secrets = tuple(secrets)
        self.counter = counter
        if model_token_budget is not None and (model_token_budget < 1 or counter is None):
            raise ValueError('model_counter_required')
        self.model_token_budget = model_token_budget
        self.strict_full_budget = bool(strict_full_budget)
        self._counts = {}
        self.last_pruning = {}

    def prune(self, snapshot: dict, step: dict, *, remaining_s: float | None = None) -> dict:
        """Lọc bằng Huy trước khi đếm hoặc gửi dữ liệu đến nhà cung cấp."""
        started = time.monotonic()
        self.last_pruning = {}
        snapshot = redact(_public_observation(snapshot), self.secrets, preserve_references=True)
        nodes = [{k: deepcopy(v) for k, v in n.items() if k in NODE_FIELDS}
                 for n in snapshot['nodes']]
        source_count = len(nodes)
        ids = [n['target_id'] for n in nodes]
        if len(ids) != len(set(ids)):
            raise ValueError('duplicate_target_id')
        by_id = {node['target_id']: node for node in nodes}
        reasons = {node['target_id']: 'integration_snapshot' for node in nodes}
        if self.mode != 'integration':
            source = DOMSnapshot(
                observation_id=snapshot['observation_id'], url=snapshot['url'],
                nodes=[DOMNode(node_id=n['target_id'], tag=n.get('tag', ''), role=n.get('role', ''),
                               name=n.get('name', ''), text=n.get('name', ''),
                               value=None if n.get('value') is None else str(n['value']),
                               scope=n.get('scope') or None, is_interactive=bool(n.get('actions')),
                               target_object=n.get('target_object')) for n in nodes],
            )
            if self.mode in {'full', 'tag_filter'}:
                chosen = DOMPruner().prune(source, mode=self.mode)
            else:
                # Không truyền điều kiện/check của Oracle cho nhánh A.
                target = deepcopy(step.get('target') or {'entity': '__no_target__', 'name': '__no_target__', 'role': 'button'})
                action_step = {'task': step.get('task', ''), 'target': target}
                conditions = deepcopy(step.get('conditions', [])) if self.mode == 'task_condition' else None
                if conditions and any(c.get('comparison_operator') == 'ui_available' and c.get('fatal_markers') for c in conditions):
                    # Dấu hiệu lỗi nghiêm trọng là một phần điều kiện, vẫn phải qua lọc và ngân sách.
                    conditions.append({'target_object': 'application_fatal'})
                chosen = DOMPruner().prune(source, mode=self.mode, step=action_step,
                                           conditions=conditions)
            nodes = [by_id[item.node_id] for item in chosen.nodes]
            reasons = chosen.reasons
        result = {'observation_id': snapshot['observation_id'], 'url': public_url(snapshot['url']),
                  'nodes': [], 'evidence': {},
                  'signals': {k: bool(snapshot.get('signals', {}).get(k, False)) for k in ('crash', 'pageerror')},
                  'token_count': None, 'tokenizer': 'unavailable'}
        full_budget_exceeded = False
        budget_overflow_kind = None
        budget_trimmed = False
        if self.mode == 'full':
            # Chế độ full không âm thầm cắt nút khi vượt trần; vượt byte không gọi API đếm.
            result['nodes'] = list(nodes)
            result['evidence'] = evidence_from_nodes(result['nodes'])
            dom = serialize_dom(result)
            dom_bytes = len(dom.encode('utf-8'))
            if dom_bytes > self.byte_budget:
                full_budget_exceeded = True
                budget_overflow_kind = 'byte'
            elif self.counter is not None:
                if dom not in self._counts:
                    left = None if remaining_s is None else remaining_s - (time.monotonic() - started)
                    if left is not None and left <= 0:
                        raise AgentError('time_budget')
                    measured = self.counter(dom, remaining_s=left)
                    if type(measured) is not int or measured < 0:
                        raise AgentError('token_count_unavailable')
                    self._counts[dom] = measured
                result['token_count'] = self._counts[dom]
                result['tokenizer'] = 'gemini_count_tokens'
                if self.model_token_budget is not None and result['token_count'] > self.model_token_budget:
                    full_budget_exceeded = True
                    budget_overflow_kind = 'token'
            result['dom_sha256'] = hashlib.sha256(dom.encode('utf-8')).hexdigest()
            self.last_pruning = {'mode': self.mode, 'source_nodes': source_count,
                                 'retained_nodes': len(result['nodes']),
                                 'dom_bytes': dom_bytes, 'byte_budget': self.token_budget,
                                 'dom_tokens': result['token_count'],
                                 'model_token_budget': self.model_token_budget,
                                 'token_count': result['token_count'], 'tokenizer': result['tokenizer'],
                                 'full_budget_exceeded': full_budget_exceeded,
                                 'budget_overflow_kind': budget_overflow_kind,
                                 'budget_trimmed': False,
                                 'reasons': {node['target_id']: reasons[node['target_id']] for node in result['nodes']},
                                 'selector': 'huy_dom_pruner',
                                 'candidate_implementation': True}
            if self.strict_full_budget and full_budget_exceeded:
                raise AgentError('full_budget_exceeded')
            return result
        # Bảo toàn đúng các lý do giữ bắt buộc, kể cả khi cần đo lại token nhiều lần.
        required_ids = {n['target_id'] for n in nodes
                        if reasons[n['target_id']] in {'action_target', 'condition_evidence'}}
        for node in nodes:
            candidate = {**result, 'nodes': result['nodes'] + [node]}
            candidate['evidence'] = evidence_from_nodes(candidate['nodes'])
            if len(serialize_dom(candidate).encode('utf-8')) <= self.byte_budget:
                result = candidate
            elif self.model_token_budget is not None and node['target_id'] in required_ids:
                raise AgentError('minimal_cluster_byte_limit')
            else:
                budget_trimmed = True
        dom = serialize_dom(result)
        if self.counter is not None:
            while True:
                if dom not in self._counts:
                    left = None if remaining_s is None else remaining_s - (time.monotonic() - started)
                    if left is not None and left <= 0:
                        raise AgentError('time_budget')
                    measured = self.counter(dom, remaining_s=left)
                    if type(measured) is not int or measured < 0:
                        raise AgentError('token_count_unavailable')
                    self._counts[dom] = measured
                result['token_count'] = self._counts[dom]
                if self.model_token_budget is None or result['token_count'] <= self.model_token_budget:
                    break
                optional = [n for n in result['nodes'] if n['target_id'] not in required_ids]
                if not optional:
                    raise AgentError('minimal_cluster_budget')
                # Bỏ nửa đuôi phụ để giới hạn số lần gọi đếm; luôn đo lại chuỗi cuối.
                drop = {n['target_id'] for n in optional[-max(1, (len(optional) + 1) // 2):]}
                result['nodes'] = [n for n in result['nodes'] if n['target_id'] not in drop]
                result['evidence'] = evidence_from_nodes(result['nodes'])
                budget_trimmed = True
                dom = serialize_dom(result)
            result['tokenizer'] = 'gemini_count_tokens'
        result['dom_sha256'] = hashlib.sha256(dom.encode('utf-8')).hexdigest()
        self.last_pruning = {'mode': self.mode, 'source_nodes': source_count,
                             'retained_nodes': len(result['nodes']),
                             'dom_bytes': len(dom.encode('utf-8')), 'byte_budget': self.token_budget,
                             'dom_tokens': result['token_count'] if self.counter is not None else None,
                             'model_token_budget': self.model_token_budget,
                             'token_count': result['token_count'], 'tokenizer': result['tokenizer'],
                             'full_budget_exceeded': False,
                             'budget_overflow_kind': None,
                             'budget_trimmed': budget_trimmed,
                             'reasons': {node['target_id']: reasons[node['target_id']] for node in result['nodes']},
                             'selector': 'integration_snapshot' if self.mode == 'integration' else 'huy_dom_pruner',
                             'candidate_implementation': True}
        return result
