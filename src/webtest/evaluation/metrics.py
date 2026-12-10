"""Chỉ số bước 9 với nhãn chuẩn, chưa kết luận và mẫu số được tách rõ.

Chỉ đưa lượt có nhãn ứng dụng hợp lệ vào ma trận; vẫn đếm lượt chưa xác minh trong tổng số.
"""

from collections import Counter
import math
import statistics

METRIC_VERSION = 'step9-metrics-v1'
FAULTS = frozenset({'ONR', 'NLE', 'CRASH'})
LABELS = ('PASS', 'ONR', 'NLE', 'CRASH')
VERDICTS = (*LABELS, 'INCONCLUSIVE', 'AGENT_ERROR', 'INFRA_ERROR')
VERIFIED = frozenset({'AUTO_OBSERVED', 'AUTO_REFERENCE', 'HUMAN_VERIFIED'})


def _ratio(numerator, denominator):
    """Lưu cả tử/mẫu; không có mẫu giữ giá trị chưa xác định."""
    return {'numerator': numerator, 'denominator': denominator,
            'value': numerator / denominator if denominator else None,
            'reason': None if denominator else 'zero_denominator'}


def _name(value, field, choices, *, nullable=False):
    """Chuẩn hóa hoa/thường nhưng từ chối nhãn chưa biết nghĩa."""
    if value is None and nullable:
        return None
    normalized = value.strip().upper() if isinstance(value, str) else None
    if normalized not in choices:
        raise ValueError('invalid_' + field)
    return normalized


def _normalize(records):
    """Kiểm ID và trạng thái nhãn trước khi cho dữ liệu vào phép đếm."""
    result, seen = [], set()
    for record in records:
        identity = record.get('attempt_id')
        if not isinstance(identity, str) or not identity.strip():
            raise ValueError('invalid_attempt_id')
        if identity in seen:
            raise ValueError('duplicate_attempt_id')
        seen.add(identity)
        item = dict(record)
        item['verdict'] = _name(item.get('verdict'), 'verdict', VERDICTS)
        item['application_label'] = _name(item.get('application_label'), 'application_label', LABELS, nullable=True)
        item['intended_label'] = _name(item.get('intended_label'), 'intended_label', LABELS, nullable=True)
        status = item.get('label_status', 'UNVERIFIED')
        if status not in VERIFIED | {'UNVERIFIED', 'DISPUTED'}:
            raise ValueError('invalid_label_status')
        if item['application_label'] is not None and status not in VERIFIED:
            raise ValueError('unverified_nonnull_label')
        result.append(item)
    return result


def _resources(records):
    """Chỉ cộng phần số liệu được quan sát; báo số dòng chưa có số liệu riêng."""
    totals = [r['observed_total_tokens'] for r in records
              if type(r.get('observed_total_tokens')) is int and r['observed_total_tokens'] >= 0]
    elapsed = [r['elapsed_s'] for r in records if type(r.get('elapsed_s')) in {int, float}
               and math.isfinite(r['elapsed_s']) and r['elapsed_s'] >= 0]
    result = {'observed_total_tokens': sum(totals) if totals else None,
              'rows_with_token_totals': len(totals), 'rows_without_token_totals': len(records) - len(totals),
              'elapsed_s_sum': sum(elapsed) if elapsed else None,
              'median_elapsed_s': statistics.median(elapsed) if elapsed else None,
              'rows_with_elapsed_s': len(elapsed), 'rows_without_elapsed_s': len(records) - len(elapsed)}
    for field in ('observed_input_tokens', 'observed_output_tokens', 'observed_thought_tokens',
                  'generate_calls', 'count_calls', 'calls_missing_usage', 'total_with_setup_s',
                  'dom_tokens_sum', 'dom_bytes_sum', 'observations'):
        values = [r[field] for r in records if type(r.get(field)) in {int, float}
                  and math.isfinite(r[field]) and r[field] >= 0]
        result[field] = sum(values) if values else None
    maxima = [r['dom_token_max'] for r in records if type(r.get('dom_token_max')) is int
              and r['dom_token_max'] >= 0]
    result['dom_token_max'] = max(maxima) if maxima else None
    return result


def summarize_records(records: list[dict]) -> dict:
    """Tổng hợp một nhóm tương thích; không tự ghép hoặc trộn các phiên chạy."""
    rows = _normalize(records)
    known = [r for r in rows if r['application_label'] is not None]
    clean = [r for r in known if r['application_label'] == 'PASS']
    faulty = [r for r in known if r['application_label'] in FAULTS]
    tp = sum(r['verdict'] in FAULTS for r in faulty)
    fp = sum(r['verdict'] in FAULTS for r in clean)
    tn = sum(r['verdict'] == 'PASS' for r in clean)
    fn_pass = sum(r['verdict'] == 'PASS' for r in faulty)
    fn_unknown = sum(r['verdict'] not in LABELS for r in faulty)
    u_clean = sum(r['verdict'] == 'INCONCLUSIVE' for r in clean)
    u_fault = sum(r['verdict'] == 'INCONCLUSIVE' for r in faulty)
    error_clean = sum(r['verdict'] in {'AGENT_ERROR', 'INFRA_ERROR'} for r in clean)
    fn_errors = sum(r['verdict'] in {'AGENT_ERROR', 'INFRA_ERROR'} for r in faulty)
    correct_type = sum(r['verdict'] == r['application_label'] for r in faulty)
    assigned_faults = [r for r in rows if r['intended_label'] in FAULTS]
    # Chỉ số kịch bản chỉ xét lượt được giao biến thể lỗi ở cả tử số và mẫu số.
    assigned_detected = sum(r['application_label'] in FAULTS and r['verdict'] in FAULTS for r in assigned_faults)
    conclusions = sum(r['verdict'] in LABELS for r in rows)
    counts = {'attempts': len(rows), 'labeled': len(known), 'known_clean': len(clean),
              'known_faults': len(faulty), 'unverified': len(rows) - len(known),
              'disputed': sum(r.get('label_status') == 'DISPUTED' for r in rows),
              'TN_PASS': tn, 'FP': fp, 'TP': tp, 'FN_PASS': fn_pass,
              'FN_UNCONCLUDED': fn_unknown, 'FN_TOTAL': fn_pass + fn_unknown,
              'U_clean': u_clean, 'U_fault': u_fault, 'ERROR_clean': error_clean, 'FN_ERROR': fn_errors,
              'operational_on_fault': sum(r.get('failure_category') in {'infrastructure', 'agent'} for r in faulty),
              'operational_on_clean': sum(r.get('failure_category') in {'infrastructure', 'agent'} for r in clean),
              'correct_fault_type': correct_type, 'wrong_fault_type': tp - correct_type,
              'assigned_fault_scenarios': len(assigned_faults), 'assigned_faults_detected': assigned_detected,
              'conclusions': conclusions, 'inconclusive': sum(r['verdict'] == 'INCONCLUSIVE' for r in rows),
              'primary_status_unknown': sum(type(r.get('primary_requested')) is not bool for r in rows),
              'injection_status_unknown_assigned_faults': sum(type(r.get('fault_injected')) is not bool for r in assigned_faults)}
    # U_fault nằm trong FN_UNCONCLUDED; không cộng lại khi kiểm tổng.
    if tn + fp + u_clean + error_clean + tp + fn_pass + fn_unknown != len(known):
        raise AssertionError('count_partition_mismatch')
    metrics = {
        'precision': _ratio(tp, tp + fp),
        'recall_verified_faults': _ratio(tp, len(faulty)),
        'f1_detection': _ratio(2 * tp, 2 * tp + fp + fn_pass + fn_unknown),
        'FPR_all_valid_normals': _ratio(fp, len(clean)),
        'FPR_decided': _ratio(fp, fp + tn),
        'conclusion_rate': _ratio(conclusions, len(rows)),
        'unknown_rate': _ratio(len(rows) - conclusions, len(rows)),
        'inconclusive_rate': _ratio(counts['inconclusive'], len(rows)),
        'fault_scenario_yield': _ratio(assigned_detected, len(assigned_faults)),
        'injection_rate': _ratio(sum(r.get('fault_injected') is True for r in assigned_faults), len(assigned_faults)),
        'fault_type_accuracy_all_known_faults': _ratio(correct_type, len(faulty)),
        'fault_type_accuracy_among_tp': _ratio(correct_type, tp),
    }
    matrix = {label: {verdict: 0 for verdict in VERDICTS} for label in LABELS}
    for row in known:
        matrix[row['application_label']][row['verdict']] += 1
    return {'metric_version': METRIC_VERSION, 'counts': counts, 'metrics': metrics,
            'confusion_matrix': matrix,
            'verdict_counts': dict(Counter(r['verdict'] for r in rows)),
            'failure_categories': dict(Counter(r.get('failure_category', 'unknown') for r in rows)),
            'operational_reasons': dict(Counter(r.get('reason') or 'unspecified' for r in rows
                                              if r['verdict'] not in LABELS)),
            'label_status_counts': dict(Counter(r.get('label_status', 'UNVERIFIED') for r in rows)),
            'resources': _resources(rows)}
