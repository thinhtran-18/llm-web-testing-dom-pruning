"""Đo bằng chứng giữ lại, không dùng kết luận hệ thống làm mẫu số coverage.

Mỗi điều kiện–thời điểm là một đơn vị. Danh sách là một bundle cần đủ
giá trị, ID và proof phạm vi; giữ một dòng đầu không thể đại diện cả bundle.
"""

_ORACLE_REASONS = {
    'conditions_match', 'conditions_mismatch', 'all_steps_passed', 'missing_evidence',
    'missing_before', 'initial_scope_mismatch', 'missing_landmark', 'invalid_initial_state',
    'unproven_absence', 'invalid_or_incomplete_proof', 'stale_evidence', 'stale_or_invalid_before',
    'missing_collection_proof', 'incomplete_or_ambiguous_collection', 'presence_scope_mismatch',
    'collection_scope_mismatch', 'missing_value', 'effect_pending', 'milestone_not_stable',
}
_OPERATIONAL_REASONS = {
    'api_error', 'rate_limited', 'auth_error', 'timeout', 'time_budget', 'case_timeout',
    'setup_error', 'setup_or_audit_error', 'infrastructure_error', 'call_budget',
    'decision_budget', 'invalid_response', 'user_stop', 'observation_timeout',
}
_PRESENCE_OPS = {'is_absent', 'is_present', 'presence', 'is_visible', 'is_hidden'}
_OPERATORS = _PRESENCE_OPS | {'increase', 'decrease', 'text_equals', 'text_exact_match',
                             'text_contains', 'url_contains', 'text_match_all', 'page_is', 'ui_available'}


def _reached(result, events, has_after):
    """Chỉ nhận đã tới Oracle khi có dấu vết đủ rõ, không đoán từ việc thiếu lỗi."""
    if result.get('steps') or any(e.get('event') in {'oracle', 'oracle_evaluation'} for e in events):
        return True
    if result.get('reason') in _ORACLE_REASONS:
        return True
    if not has_after and result.get('reason') in _OPERATIONAL_REASONS:
        return False
    return None


def _unavailable(reason, reached):
    """Để N/A nếu không xác định được dữ liệu cần chấm, không giả coverage bằng 0."""
    return {'coverage': {'numerator': None, 'denominator': None, 'value': None, 'reason': reason},
            'units': [], 'oracle_reached': reached,
            'missing_evidence_status': 'NOT_REACHED' if reached is False else 'UNKNOWN',
            'availability_reason': reason}


def _select(observations, phase, result):
    """Chọn snapshot đúng final evidence; observe đến muộn không thay after đã dùng."""
    candidates = [o for p, o in observations if p == phase]
    final = result.get(phase)
    if not isinstance(final, dict):
        return None
    matches = [o for o in candidates if o.get('evidence') == final]
    if not matches:
        return None
    return matches[0] if phase == 'before' else matches[-1]


def _proof_error(current, observation, kind=None, scope=None):
    """Kiểm proof đầy đủ, cùng snapshot và phạm vi mà điều kiện yêu cầu."""
    proof = current.get('proof')
    if not isinstance(proof, dict):
        return 'missing_proof'
    identity = observation.get('observation_id')
    if (proof.get('kind') not in {'presence', 'collection'}
            or (kind is not None and proof.get('kind') != kind)
            or proof.get('complete') is not True):
        return 'incomplete_or_wrong_proof_kind'
    if (not isinstance(proof.get('scope'), str) or not proof['scope'].strip()
            or (scope is not None and proof['scope'] != scope)):
        return 'scope_mismatch'
    if current.get('source_observation_id') != identity or proof.get('observation_id') != identity:
        return 'stale_proof'
    return None


def _unit_error(cond, observation, phase):
    """Xác minh dữ liệu đủ dùng, không yêu cầu giá trị bằng đáp án kỳ vọng."""
    target = cond.get('target_object')
    current = observation['evidence'].get(target)
    if not isinstance(current, dict) or type(current.get('present')) is not bool:
        return 'missing_target'
    source = current.get('source_id')
    nodes = [n for n in observation['nodes'] if n.get('target_id') == source and n.get('target_object') == target]
    if not isinstance(source, str) or not source or len(nodes) != 1:
        return 'missing_or_ambiguous_source_node'
    node = nodes[0]
    if node.get('present', True) != current['present']:
        return 'source_value_mismatch'
    for field in ('value', 'visible', 'proof', 'source_observation_id'):
        if field in current and node.get(field) != current[field]:
            return 'source_value_mismatch'
    if ('source_observation_id' in current
            and current['source_observation_id'] != observation.get('observation_id')):
        return 'stale_source'
    scope = cond.get('scope')
    if current.get('proof') is not None:
        error = _proof_error(current, observation, scope=scope)
        if error:
            return error
    elif scope:
        return 'missing_scope_proof'
    if current['present'] is False:
        error = _proof_error(current, observation, kind='presence', scope=scope)
        if error:
            return error
    op = cond.get('comparison_operator')
    if phase == 'before':
        if 'initial_present' in cond:
            return None
        if not current['present'] or current.get('value') is None:
            return 'missing_before_value'
    elif op in _PRESENCE_OPS:
        visible = current.get('visible', current['present'])
        return None if type(visible) is bool and (current['present'] or visible is False) else 'invalid_visibility'
    elif not current['present'] or current.get('value') is None:
        return 'missing_value'
    value = current.get('value')
    if op in {'increase', 'decrease'}:
        try:
            int(str(value).strip())
        except (TypeError, ValueError):
            return 'invalid_number'
    if phase == 'after' and op == 'text_match_all':
        error = _proof_error(current, observation, kind='collection', scope=scope)
        if error:
            return error
        proof = current['proof']
        ids = proof.get('ids')
        if (not isinstance(value, list) or any(not isinstance(v, str) for v in value) or not isinstance(ids, list)
                or any(not isinstance(i, str) or not i for i in ids)
                or len(set(ids)) != len(ids) or type(proof.get('total')) is not int
                or proof['total'] != len(value) or len(ids) != len(value)):
            return 'incomplete_collection'
        if not scope and not (proof['scope'] == 'current_page' or proof['scope'].startswith('current_page:')):
            return 'unsupported_collection_scope'
    if phase == 'after' and op in {'page_is', 'ui_available'}:
        marker = cond.get('landmark') if op == 'page_is' else cond.get('expected_value')
        text = ' '.join(str(n.get('name', '')) for n in observation['nodes'])
        if not isinstance(marker, str) or not marker or marker not in text:
            return 'missing_landmark'
    return None


def measure_evidence(case: dict, events: list[dict], result: dict) -> dict:
    """Đo các bundle điều kiện–thời điểm trên đúng snapshot mà lượt đã sử dụng."""
    steps = case.get('steps', [])
    observations = [(e.get('phase'), e['observation']) for e in events
                    if e.get('event') == 'observation' and isinstance(e.get('observation'), dict)]
    reached = _reached(result, events, any(p == 'after' for p, _ in observations))
    if len(steps) != 1:
        return _unavailable('unsupported_multi_step' if steps else 'missing_case_steps', reached)
    step = steps[0]
    relevant = [(e.get('phase'), e['observation']) for e in events
                if e.get('event') == 'observation' and isinstance(e.get('observation'), dict)
                and e.get('step_id', step.get('step_id')) == step.get('step_id')]
    if not relevant:
        return _unavailable('missing_observation_logs', reached)
    if result.get('reason') == 'defined_fatal_marker':
        return _unavailable('fatal_preempts_dom_conditions', reached)
    if str(result.get('verdict', '')).upper() == 'CRASH':
        return _unavailable('crash_without_final_dom', reached)
    after = _select(relevant, 'after', result)
    if after is None:
        reason = 'crash_without_final_dom' if str(result.get('verdict', '')).upper() == 'CRASH' else 'missing_final_after_snapshot'
        return _unavailable(reason, reached)
    conditions = step.get('conditions', [])
    if not conditions:
        return _unavailable('missing_conditions', reached)
    if any(c.get('comparison_operator') not in _OPERATORS for c in conditions):
        return _unavailable('unsupported_condition_operator', reached)
    identities = [c.get('condition_id') for c in conditions]
    if any(not isinstance(i, str) or not i for i in identities) or len(set(identities)) != len(identities):
        return _unavailable('invalid_condition_ids', reached)
    required_before = any('initial_present' in c or 'initial_value' in c or c.get('comparison_operator') in {'increase', 'decrease'} for c in conditions)
    before = _select(relevant, 'before', result)
    if required_before and before is None:
        return _unavailable('missing_pinned_before_snapshot', reached)
    for observation in [after] + ([before] if required_before else []):
        if (not isinstance(observation.get('nodes'), list) or not isinstance(observation.get('evidence'), dict)
                or not isinstance(observation.get('observation_id'), str)):
            return _unavailable('invalid_snapshot_contract', reached)
    units = []
    for cond in conditions:
        phases = ['after']
        if 'initial_present' in cond or 'initial_value' in cond or cond.get('comparison_operator') in {'increase', 'decrease'}:
            phases.insert(0, 'before')
        for phase in phases:
            error = _unit_error(cond, before if phase == 'before' else after, phase)
            units.append({'condition_id': cond.get('condition_id'), 'target_object': cond.get('target_object'),
                          'phase': phase, 'valid': error is None, 'reason': error})
    numerator, denominator = sum(u['valid'] for u in units), len(units)
    missing = ('NOT_REACHED' if reached is False else 'UNKNOWN' if reached is None
               else 'SUFFICIENT' if numerator == denominator else 'MISSING')
    return {'coverage': {'numerator': numerator, 'denominator': denominator,
                         'value': numerator / denominator, 'reason': None},
            'units': units, 'oracle_reached': reached, 'missing_evidence_status': missing,
            'availability_reason': None}
