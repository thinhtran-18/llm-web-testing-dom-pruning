"""Tổng hợp kết quả thực nghiệm, giữ rõ lượt lỗi và nhãn chưa xác minh.

Báo cáo bước 7 dùng bộ đếm này; bước 9 có quy tắc mẫu số riêng.
"""

from collections import Counter

FAULTS = {'ONR', 'NLE', 'CRASH'}


def summarize(rows):
    """Tính chỉ số đầu-cuối; lượt chưa kết luận có lỗi thật vẫn là bỏ sót."""
    # Nhãn chưa xác minh vẫn nằm trong số lượt chạy, ngoài mẫu số đúng/sai.
    scored = [r for r in rows if r.get('label') in FAULTS | {'PASS'}]
    faulty = [r for r in scored if r['label'] in FAULTS]
    clean = [r for r in scored if r['label'] == 'PASS']
    detected = sum(r.get('verdict') in FAULTS for r in faulty)
    alarms = sum(r.get('verdict') in FAULTS for r in clean)
    assigned_faults = [r for r in rows if r.get('intended_label', r.get('label')) in FAULTS]
    return {'runs': len(rows), 'scored_runs': len(scored),
            'verified_fault_runs': len(faulty), 'verified_clean_runs': len(clean),
            'assigned_fault_scenarios': len(assigned_faults),
            'fault_scenario_yield': detected / len(assigned_faults) if assigned_faults else None,
            'fault_injection_rate': sum(r.get('fault', {}).get('injected') is True for r in assigned_faults) / len(assigned_faults) if assigned_faults else None,
            'fault_recall': detected / len(faulty) if faulty else None,
            'false_alarm_rate': alarms / len(clean) if clean else None,
            'fault_type_accuracy': sum(r.get('verdict') == r['label'] for r in faulty) / len(faulty) if faulty else None,
            'conclusion_rate': sum(r.get('verdict') in FAULTS | {'PASS'} for r in rows) / len(rows) if rows else None,
            'verdicts': dict(Counter(r.get('verdict', 'UNKNOWN') for r in rows)),
            'inconclusive_reasons': dict(Counter(r.get('reason') for r in rows if r.get('verdict') == 'INCONCLUSIVE'))}
