"""Kiểm tra hợp đồng và quyền dùng đích trước khi chạm trình duyệt."""

import json
from functools import lru_cache
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[3]


class CommandError(ValueError):
    """Lỗi dữ liệu Agent có mã an toàn để ghi log hoặc yêu cầu sửa."""

    def __init__(self, code: str):
        """Chỉ giữ mã lỗi, không đưa dữ liệu nhạy cảm vào thông báo."""
        self.code = code
        super().__init__(code)


@lru_cache(maxsize=4)
def validator(name: str) -> Draft202012Validator:
    """Đọc một schema của dự án và tái sử dụng bộ kiểm tra."""
    schema = json.loads((ROOT / 'contracts' / f'{name}.schema.json').read_text('utf-8'))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def validate_decision(decision: dict) -> dict:
    """Chấp nhận đúng một quyết định, từ chối trường hoặc lệnh lạ."""
    if not validator('agent-decision').is_valid(decision):
        raise CommandError('invalid_decision')
    return decision


def validate_action(action: dict, observation: dict) -> dict:
    """Kiểm tra snapshot, ID duy nhất và khả năng của đích đã được cấp."""
    if not validator('agent-action').is_valid(action):
        raise CommandError('invalid_action')
    if action['observation_id'] != observation['observation_id']:
        raise CommandError('stale_observation')
    # Kể cả ID hợp lệ theo schema vẫn có thể trùng trong một snapshot.
    nodes = [n for n in observation['nodes'] if n['target_id'] == action['target_id']]
    if len(nodes) != 1:
        raise CommandError('ambiguous_or_missing_target')
    if action['action'] not in nodes[0].get('actions', []):
        raise CommandError('unsupported_action')
    return action
