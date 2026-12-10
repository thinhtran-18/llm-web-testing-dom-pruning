"""Chuẩn hóa bản ghi hồi cứu; nhãn đến từ nguồn đối chiếu, không từ verdict.

Đọc kết quả bước 7/8, ghép nhãn tham chiếu và giữ mã lượt để truy lại dữ liệu gốc.
"""

from urllib.parse import urlsplit

FAULTS = {'ONR', 'NLE', 'CRASH'}
VERDICTS = FAULTS | {'PASS', 'INCONCLUSIVE', 'AGENT_ERROR', 'INFRA_ERROR'}


def normalize_verdict(value):
    """Chuẩn hóa chữ hoa nhưng không âm thầm biến nhãn lạ thành chưa kết luận."""
    result = str(value).upper()
    if result not in VERDICTS:
        raise ValueError('unsupported_verdict')
    return result


def failure_category(reason):
    """Nhóm nguyên nhân phục vụ chẩn đoán, không thay đổi kết luận nguồn."""
    if reason in {'api_error', 'auth_error', 'rate_limited', 'timeout', 'infrastructure_error', 'setup_or_audit_error'}:
        return 'infrastructure'
    if reason in {'agent_blocked', 'unverified_action', 'repeated_business_action', 'premature_finish',
                  'invalid_response', 'invalid_decision', 'invalid_action', 'call_budget', 'decision_budget',
                  'out_of_task_order', 'out_of_task_cart_mutation'}:
        return 'agent'
    if any(part in reason for part in ('missing', 'proof', 'stale', 'scope', 'evidence')):
        return 'evidence_gap'
    if reason in {'observation_timeout', 'milestone_not_stable', 'case_timeout', 'time_budget'}:
        return 'wait_uncertain'
    return 'none'


def primary_requested(events, case_id):
    """Tái dựng thao tác chính bước 7 từ snapshot đã cấp và sự kiện thực thi."""
    observations = {e['observation']['observation_id']: e['observation'] for e in events if e.get('event') == 'observation'}
    for event in events:
        if event.get('event') != 'execution' or not event.get('execution', {}).get('dispatched'):
            continue
        action = event.get('action', {})
        obs = observations.get(action.get('observation_id'), {})
        node = next((n for n in obs.get('nodes', []) if n.get('target_id') == action.get('target_id')), {})
        name = node.get('name', '').casefold()
        path = urlsplit(obs.get('url', '')).path.rstrip('/')
        if action.get('action') == 'click' and node.get('role') == 'button' and (
                (case_id == 'DN-01' and name == 'đăng nhập' and path == '/vi/sign-in')
                or (case_id == 'GH-02' and 'thêm vào giỏ' in name and path.endswith('/demo-galaxy-s24-ultra'))
                or (case_id == 'TT-03' and ('kiểm tra đơn' in name or 'xem lại' in name))):
            return True
    return False if events else None


def normalize_record(row, *, adapter, run_id, cohort, config, reference, events, source_path, row_index):
    """Ghép nguồn nhãn độc lập và giữ nguyên verdict, kể cả lỗi trước/sau thao tác."""
    if adapter not in {'step7', 'step8'}:
        raise ValueError('unsupported_adapter')
    case_id, variant = row['case_id'], row.get('variant', 'none')
    stage = row.get('stage', 'llm')
    repeat = row.get('repeat', 1)
    if type(repeat) is not int or repeat < 1:
        raise ValueError('invalid_repeat')
    verdict = normalize_verdict(row['verdict'])
    intended = row.get('expected_application') if adapter == 'step8' else row.get('intended_label')
    if intended is not None:
        intended = normalize_verdict(intended)
    if intended not in FAULTS | {'PASS'}:
        raise ValueError('invalid_application_expectation')
    fault = row.get('fault', {})
    injected = fault.get('injected') if type(fault.get('injected')) is bool else None
    requested = fault.get('primary_requested', primary_requested(events, case_id))
    prepared = any(e.get('event') == 'configuration' and isinstance(e.get('fixture'), dict)
                   and e['fixture'].get('case_id') == case_id for e in events)
    ref_valid = bool(reference and reference.get('verified') is True and reference.get('application_label') == intended)
    observed = row.get('application_observed')
    observed = normalize_verdict(observed) if observed is not None else None
    label, status, eligibility = None, 'UNVERIFIED', 'reference_not_verified'
    if ref_valid and prepared:
        if intended == 'PASS':
            # Một input chuẩn hợp lệ không bị loại chỉ vì Agent/API không ra quyết định.
            label = 'PASS'
            status = 'AUTO_OBSERVED' if row.get('audit_verified') is True and observed == 'PASS' else 'AUTO_REFERENCE'
            eligibility = 'verified_clean_input'
        elif injected is not True:
            eligibility = 'fault_not_triggered'
        elif observed is not None and observed != intended:
            status, eligibility = 'DISPUTED', 'observation_conflicts_with_reference'
        else:
            label = intended
            status = 'AUTO_OBSERVED' if row.get('audit_verified') is True and observed == intended else 'AUTO_REFERENCE'
            eligibility = 'verified_fault_observed' if status == 'AUTO_OBSERVED' else 'verified_reference_and_injection'
    elif ref_valid:
        eligibility = 'fixture_not_confirmed'
    reason = str(row.get('reason', 'unknown'))
    identity = '/'.join(str(v) for v in (run_id, stage, case_id, variant, row['mode'], repeat))
    result = {'record_version': 'step9-v1', 'attempt_id': identity, 'run_id': run_id, 'cohort': cohort,
              'adapter': adapter, 'case_id': case_id, 'variant': variant, 'stage': stage, 'mode': row['mode'],
              'repeat': repeat, 'raw_verdict': row['verdict'], 'verdict': verdict, 'reason': reason,
              'failure_category': failure_category(reason), 'application_label': label, 'intended_label': intended,
              'original_label': row.get('label'), 'expected_oracle': row.get('expected_oracle', intended),
              'label_status': status, 'eligibility_reason': eligibility, 'label_source': reference.get('path') if reference else None,
              'human_verified': False, 'fault_injected': injected, 'primary_requested': requested,
              'scenario_activated': prepared and (variant == 'none' or injected is True),
              'prepared': prepared, 'attempt_status': 'SETUP_FAILED' if reason == 'setup_or_audit_error' else 'RESULT_RECORDED',
              'model': config.get('model'), 'prompt_version': config.get('prompt_version'),
              'source_path': source_path, 'source_row_index': row_index, 'rerun_of': None,
              'post_audit_observed': observed, 'audit_verified': row.get('audit_verified'),
              'elapsed_s': row.get('elapsed_s'), 'total_with_setup_s': row.get('total_with_setup_s'),
              'generate_calls': row.get('generate_calls'), 'count_calls': row.get('count_calls')}
    if result['expected_oracle'] is not None:
        result['expected_oracle'] = normalize_verdict(result['expected_oracle'])
    return result
