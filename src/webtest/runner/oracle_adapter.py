"""Chấm bằng chứng đã lọc; không hỏi trang hoặc API để cứu kết luận gốc.

Tách điều kiện sai khỏi tình huống thiếu bằng chứng, chưa ổn định hoặc sập trang.
"""


def _proof_valid(current, kind, observation_id=None):
    """Kiểm nguồn snapshot, phạm vi và độ đầy đủ của chứng cứ tổng hợp."""
    proof = current.get('proof')
    if not isinstance(proof, dict):
        return False
    source = current.get('source_observation_id')
    return (kind in {'presence', 'collection'} and proof.get('kind') == kind and proof.get('complete') is True
            and isinstance(proof.get('scope'), str) and bool(proof['scope'].strip())
            and isinstance(current.get('source_id'), str) and bool(current['source_id'])
            and isinstance(source, str) and bool(source)
            and proof.get('observation_id') == source
            and (observation_id is None or source == observation_id))


def _source_matches(current, observation_id):
    """Giữ dữ liệu scalar cũ, nhưng không chấp nhận mã nguồn snapshot sai."""
    return (isinstance(current, dict) and (observation_id is None
            or 'source_observation_id' not in current
            or current['source_observation_id'] == observation_id))


def _value_result(cond, current, previous, observation_id=None):
    """Trả kết quả một điều kiện; việc chốt nhãn và thời hạn thuộc lớp ngoài."""
    op = cond.get('comparison_operator')
    expected = cond.get('expected_value')
    if not isinstance(current, dict) or type(current.get('present')) is not bool:
        return 'INCONCLUSIVE', 'missing_evidence'
    if not _source_matches(current, observation_id):
        return 'INCONCLUSIVE', 'stale_evidence'
    if current.get('proof') is not None:
        proof = current['proof']
        if not isinstance(proof, dict) or not _proof_valid(current, proof.get('kind'), observation_id):
            return 'INCONCLUSIVE', 'invalid_or_incomplete_proof'
    # Vắng mặt có chứng cứ khác với nút bị bộ lọc loại khỏi snapshot.
    if current['present'] is False and not _proof_valid(current, 'presence', observation_id):
        return 'INCONCLUSIVE', 'unproven_absence'

    if op in {'is_present', 'is_absent', 'is_visible', 'is_hidden', 'presence'}:
        if cond.get('scope') and (not isinstance(current.get('proof'), dict)
                                  or current['proof'].get('scope') != cond['scope']):
            return 'INCONCLUSIVE', 'presence_scope_mismatch'
        if op == 'presence':
            if type(expected) is not bool:
                return 'INCONCLUSIVE', 'invalid_presence_expectation'
            matches = current['present'] == expected
        elif op in {'is_present', 'is_absent'}:
            matches = current['present'] == (op == 'is_present')
        else:
            visible = current.get('visible', current['present'])
            if type(visible) is not bool or (not current['present'] and visible):
                return 'INCONCLUSIVE', 'invalid_visibility'
            matches = visible == (op == 'is_visible')
        return ('PASS', 'condition_matches') if matches else ('ONR', 'condition_mismatch')

    if not current['present'] or 'value' not in current:
        return 'INCONCLUSIVE', 'missing_value'
    actual = current['value']
    if op in {'increase', 'decrease'}:
        if not isinstance(previous, dict) or previous.get('present') is not True or 'value' not in previous:
            return 'INCONCLUSIVE', 'missing_before'
        try:
            old, new, delta = (int(str(v).strip()) for v in (previous['value'], actual, expected))
            if delta < 0:
                raise ValueError('negative_delta')
        except (TypeError, ValueError):
            return 'INCONCLUSIVE', 'invalid_number'
        matches = new == old + (delta if op == 'increase' else -delta)
    elif op in {'text_exact_match', 'text_equals'}:
        matches = str(actual).strip() == str(expected)
    elif op in {'text_contains', 'url_contains'}:
        matches = str(expected) in str(actual)
        if not matches and op == 'url_contains':
            return 'NLE', 'wrong_stable_path'
    elif op == 'text_match_all':
        if not isinstance(actual, list) or not _proof_valid(current, 'collection', observation_id):
            return 'INCONCLUSIVE', 'missing_collection_proof'
        proof = current['proof']
        ids = proof.get('ids')
        if (not isinstance(ids, list) or any(not isinstance(i, str) or not i for i in ids)
                or len(set(ids)) != len(ids) or type(proof.get('total')) is not int
                or proof['total'] != len(ids) or len(ids) != len(actual)):
            return 'INCONCLUSIVE', 'incomplete_or_ambiguous_collection'
        minimum = cond.get('min_count', 1)
        mode = cond.get('match_mode', 'contains')
        if type(minimum) is not int or minimum < 0 or mode not in {'contains', 'exact'}:
            return 'INCONCLUSIVE', 'invalid_collection_condition'
        scope = cond.get('scope', cond.get('list_scope', 'current_page'))
        actual_scope = proof['scope']
        if (not isinstance(scope, str) or (scope != 'current_page' and not scope.startswith('current_page:'))):
            return 'INCONCLUSIVE', 'unsupported_collection_scope'
        if (scope != 'current_page' and actual_scope != scope) or (
                scope == 'current_page' and actual_scope != scope and not actual_scope.startswith('current_page:')):
            return 'INCONCLUSIVE', 'collection_scope_mismatch'
        matches = len(actual) >= minimum and all(
            str(value).strip() == str(expected) if mode == 'exact' else str(expected) in str(value)
            for value in actual)
    else:
        return 'INCONCLUSIVE', 'unsupported_operator'
    return ('PASS', 'condition_matches') if matches else ('ONR', 'condition_mismatch')


def evaluate_step(step: dict, evidence: dict, execution: dict) -> dict:
    """Ưu tiên crash, kiểm đủ chứng cứ và chỉ chốt ONR sau thời hạn chung."""
    base = {'verdict': 'INCONCLUSIVE', 'reason': 'missing_evidence'}
    if execution.get('signals', {}).get('crash') is True:
        return {'verdict': 'CRASH', 'reason': 'page_crash'}
    if execution.get('action_ok') is not True:
        return {**base, 'reason': 'unverified_action'}
    before = evidence.get('before', {})
    after = evidence.get('after', {})
    if not isinstance(before, dict) or not isinstance(after, dict):
        return {**base, 'reason': 'invalid_evidence'}
    observation_id = evidence.get('after_observation_id')
    conditions = step.get('conditions', [])
    # Màn lỗi đã khai báo cần chứng cứ riêng, không tìm từ khóa trong body tùy ý.
    fatal = after.get('application_fatal', {})
    if isinstance(fatal, dict) and fatal.get('present') is True and _proof_valid(fatal, 'presence', observation_id):
        for cond in conditions:
            if cond.get('comparison_operator') == 'ui_available':
                markers = cond.get('fatal_markers', [])
                if any(isinstance(m, str) and m and m in str(fatal.get('value', '')) for m in markers):
                    return {'verdict': 'CRASH', 'reason': 'defined_fatal_marker',
                            'condition_id': cond.get('condition_id')}
    if execution.get('stable') is not True or execution.get('milestone_reached') is not True:
        return {**base, 'reason': 'milestone_not_stable'}
    # Một đường dẫn sai đã ổn định có nhãn riêng ngay cả khi mất dữ liệu thường.
    for cond in conditions:
        current = after.get(cond.get('target_object'))
        if cond.get('target_object') == 'page_path' and isinstance(current, dict) and current.get('present') is True and 'value' in current:
            op = cond.get('comparison_operator')
            if op in {'text_equals', 'text_exact_match', 'url_contains'}:
                result, _ = _value_result(cond, current, None, observation_id)
                if result in {'ONR', 'NLE'}:
                    return {'verdict': 'NLE', 'reason': 'wrong_stable_path', 'condition_id': cond.get('condition_id')}
    if not conditions:
        return base
    details = []
    for cond in conditions:
        target = cond.get('target_object')
        previous = before.get(target)
        if 'initial_present' in cond and cond.get('scope'):
            proof = previous.get('proof') if isinstance(previous, dict) else None
            if not isinstance(proof, dict) or proof.get('scope') != cond['scope']:
                return {**base, 'reason': 'initial_scope_mismatch', 'condition_id': cond.get('condition_id'), 'details': details}
        if ('initial_value' in cond or 'initial_present' in cond or cond.get('comparison_operator') in {'increase', 'decrease'}) and isinstance(previous, dict):
            previous_id = evidence.get('before_observation_id')
            if not _source_matches(previous, previous_id) or (previous.get('proof') is not None and not _proof_valid(previous, 'presence', previous_id)):
                return {**base, 'reason': 'stale_or_invalid_before', 'condition_id': cond.get('condition_id'), 'details': details}
        if 'initial_present' in cond:
            expected_present = cond['initial_present']
            if type(expected_present) is not bool:
                return {**base, 'reason': 'invalid_initial_condition', 'condition_id': cond.get('condition_id'), 'details': details}
            if not isinstance(previous, dict) or type(previous.get('present')) is not bool:
                return {**base, 'reason': 'missing_before', 'condition_id': cond.get('condition_id'), 'details': details}
            if not previous['present'] and not _proof_valid(previous, 'presence', evidence.get('before_observation_id')):
                return {**base, 'reason': 'missing_before', 'condition_id': cond.get('condition_id'), 'details': details}
            if previous['present'] != expected_present:
                return {**base, 'reason': 'invalid_initial_state', 'condition_id': cond.get('condition_id'), 'details': details}
        if 'initial_value' in cond:
            if not isinstance(previous, dict) or previous.get('present') is not True or 'value' not in previous:
                return {**base, 'reason': 'missing_before', 'condition_id': cond.get('condition_id'), 'details': details}
            if str(previous['value']) != str(cond['initial_value']):
                return {**base, 'reason': 'invalid_initial_state', 'condition_id': cond.get('condition_id'), 'details': details}
        op = cond.get('comparison_operator')
        if op in {'page_is', 'ui_available'}:
            current = after.get(target)
            text = evidence.get('after_text', '')
            if not isinstance(current, dict) or current.get('present') is not True:
                result, reason = 'INCONCLUSIVE', 'missing_evidence'
            elif not _source_matches(current, observation_id) or (current.get('proof') is not None and not _proof_valid(current, 'presence', observation_id)):
                result, reason = 'INCONCLUSIVE', 'stale_or_invalid_evidence'
            elif op == 'page_is':
                result, reason = ('PASS', 'condition_matches') if cond.get('landmark') and cond['landmark'] in text else ('INCONCLUSIVE', 'missing_landmark')
            else:
                result, reason = ('PASS', 'condition_matches') if str(cond.get('expected_value')) in text else ('INCONCLUSIVE', 'missing_landmark')
        else:
            result, reason = _value_result(cond, after.get(target), previous, observation_id)
        details.append({'condition_id': cond.get('condition_id'), 'target_object': target,
                        'verdict': result, 'reason': reason})
    unknown = next((d for d in details if d['verdict'] == 'INCONCLUSIVE'), None)
    if unknown:
        return {**base, 'reason': unknown['reason'], 'condition_id': unknown['condition_id'], 'details': details}
    mismatch = next((d for d in details if d['verdict'] != 'PASS'), None)
    if mismatch:
        # Cờ bỏ trống giữ tương thích cho bộ gọi Oracle cũ đã quan sát xong.
        if mismatch['verdict'] == 'ONR' and execution.get('deadline_exhausted', True) is not True:
            return {**base, 'reason': 'effect_pending', 'condition_id': mismatch['condition_id'], 'details': details}
        return {'verdict': mismatch['verdict'], 'reason': 'conditions_mismatch',
                'condition_id': mismatch['condition_id'], 'details': details}
    return {'verdict': 'PASS', 'reason': 'conditions_match', 'details': details}
