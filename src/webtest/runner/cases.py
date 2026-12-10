"""Chuẩn hóa ca v0.1 và v0.2, giữ nguyên ngữ nghĩa điều kiện cũ.

Luôn trả bản sao đã kiểm tra; đầu vào có thể dùng chung cho nhiều lượt.
"""

from copy import deepcopy
import json
from pathlib import Path

from .validation import CommandError, validator


def normalize_case(raw: dict) -> dict:
    """Kiểm tra ca, chuyển check cũ thành điều kiện mà không sửa nguồn."""
    if not validator('test-case').is_valid(raw):
        raise CommandError('invalid_case')
    result = deepcopy(raw)
    seen_steps = set()
    seen_conditions = set()
    for step in result['steps']:
        if step['step_id'] in seen_steps:
            raise CommandError('duplicate_step')
        seen_steps.add(step['step_id'])
        if step['wait']['settle_ms'] > step['wait']['timeout_ms']:
            raise CommandError('invalid_wait')
        if 'check' in step:
            check = step['check']
            op = check['op']
            condition = {'condition_id': step['step_id'] + '-check',
                         'observation_milestone': 'step_stable'}
            if op == 'number_delta':
                delta = check['delta']
                ref = check['ref']
                condition.update(target_object='legacy:' + '|'.join(ref[k] for k in ('scope', 'entity', 'field')),
                                 comparison_operator='increase' if delta >= 0 else 'decrease',
                                 expected_value=abs(delta))
            elif op == 'page_is':
                condition.update(target_object='page_path', comparison_operator='page_is',
                                 expected_value=check['path'], landmark=check['landmark'])
            else:
                condition.update(target_object='ui_available', comparison_operator='ui_available',
                                 expected_value=check['landmark'], fatal_markers=check['fatal_markers'])
            step['conditions'] = [condition]
        for condition in step['conditions']:
            identity = condition['condition_id']
            if identity in seen_conditions:
                raise CommandError('duplicate_condition')
            seen_conditions.add(identity)
    # Giữ phiên bản nguồn để phân biệt định dạng lưu trên đĩa và hợp đồng runtime.
    result['source_schema_version'] = raw['schema_version']
    result['schema_version'] = 'runner-0.1'
    return result


def load_case(path: str | Path) -> dict:
    """Đọc UTF-8 và chuẩn hóa trước khi chuẩn bị trạng thái trình duyệt."""
    return normalize_case(json.loads(Path(path).read_text(encoding='utf-8')))
