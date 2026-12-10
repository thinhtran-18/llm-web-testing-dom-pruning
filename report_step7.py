"""Đọc toàn bộ log bước 7, xuất bảng số liệu và báo cáo dễ đọc."""

import argparse
from collections import Counter
import csv
import hashlib
import html
import json
from pathlib import Path
import statistics

from src.webtest.runner.measurement import summarize


def resource_totals(events):
    """Cộng usage quan sát được, kể cả quyết định bị từ chối; không bù số thiếu."""
    decisions = [e for e in events if e.get('event') in {'decision', 'decision_rejected'}]
    observations = [e['pruning'] for e in events if e.get('event') == 'observation']
    fields = {'observed_input_tokens': 'prompt_token_count',
              'observed_output_tokens': 'candidates_token_count',
              'observed_thought_tokens': 'thoughts_token_count',
              'observed_total_tokens': 'total_token_count'}
    result = {}
    for output, field in fields.items():
        values = [e['usage'][field] for e in decisions if isinstance(e.get('usage'), dict) and field in e['usage']]
        result[output] = sum(values) if values else None
    result['calls_missing_usage'] = sum(not isinstance(e.get('usage'), dict) for e in decisions)
    result['dom_tokens_sum'] = sum(e['dom_tokens'] for e in observations if e.get('dom_tokens') is not None)
    result['dom_bytes_sum'] = sum(e['dom_bytes'] for e in observations)
    result['observations'] = len(observations)
    result['dom_token_max'] = max((e.get('dom_tokens') or 0 for e in observations), default=0)
    return result


def main():
    """Tạo báo cáo từ kết quả đã lưu; không gọi API hoặc thay kết luận gốc."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--verification-dir', type=Path, help='Đợt xác minh bổ sung; giữ nguyên kết luận gốc.')
    args = parser.parse_args()
    root = args.directory.resolve()
    rows = json.loads((root / 'results.json').read_text('utf-8'))
    verification = json.loads((root / 'verification.json').read_text('utf-8'))
    replay = json.loads((root / 'replay.json').read_text('utf-8'))
    supplemental = None
    if args.verification_dir:
        supplemental = args.verification_dir.resolve()
        original_config = json.loads((root / 'configuration.json').read_text('utf-8'))
        checked_config = json.loads((supplemental / 'configuration.json').read_text('utf-8'))
        if original_config['app_source_sha256'] != checked_config['app_source_sha256']:
            raise ValueError('verification_app_version_mismatch')
        for path, digest in original_config['files_sha256'].items():
            if path.replace('\\', '/').startswith(('demo/', 'datasets/')) and checked_config['files_sha256'].get(path) != digest:
                raise ValueError('verification_fixture_version_mismatch')
        verification = json.loads((supplemental / 'verification.json').read_text('utf-8'))
        labels = {(v['case_id'], v['variant']): v for v in verification}
        for row in rows:
            checked = labels[(row['case_id'], row['variant'])]
            row['original_label'] = row['label']
            row['label'] = checked['expected'] if (checked['verified'] and row.get('reason') != 'setup_or_audit_error'
                            and (row['variant'] == 'none' or row.get('fault', {}).get('injected'))) else None
    for row in rows:
        path = root / row['directory'] / 'events.jsonl'
        events = [json.loads(line) for line in path.read_text('utf-8').splitlines()] if path.exists() else []
        row.update(resource_totals(events))
    metrics = {}
    for mode in ('task_only', 'task_condition'):
        selected = [r for r in rows if r['mode'] == mode]
        resources = {}
        for field in ('observed_input_tokens', 'observed_output_tokens', 'observed_thought_tokens',
                      'observed_total_tokens', 'calls_missing_usage', 'dom_tokens_sum',
                      'dom_bytes_sum', 'generate_calls', 'count_calls', 'elapsed_s'):
            values = [r[field] for r in selected if isinstance(r.get(field), (int, float))]
            resources[field] = sum(values) if values else None
        elapsed = [r['elapsed_s'] for r in selected if isinstance(r.get('elapsed_s'), (int, float))]
        resources['median_elapsed_s'] = statistics.median(elapsed) if elapsed else None
        metrics[mode] = {**summarize(selected), 'resources': resources}
    summary = {'metrics': metrics, 'verification_passed': sum(v['verified'] for v in verification),
               'verification_total': len(verification), 'replay_statuses': {},
               'supplemental_verification': str(supplemental) if supplemental else None,
               'measurement_source_sha256': hashlib.sha256((Path(__file__).parent / 'src/webtest/runner/measurement.py').read_bytes()).hexdigest(),
               'report_source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    # Đếm một lượt và vẫn xuất số 0 cho tổ hợp vắng mặt để giữ cấu trúc báo cáo cũ.
    replay_counts = Counter((r['budget'], r['mode'], r['status']) for r in replay)
    replay_statuses = sorted({r['status'] for r in replay})
    for budget in sorted({r['budget'] for r in replay}):
        summary['replay_statuses'][str(budget)] = {
            mode: {status: replay_counts[budget, mode, status] for status in replay_statuses}
            for mode in metrics
        }
    (root / 'analysis.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    fields = list(dict.fromkeys(k for row in rows for k in row if k not in {'before', 'after', 'steps', 'fault'}))
    with (root / 'results.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)
    text = ['# Báo cáo bước 7', '',
            'Đã chạy trên AuraMart cục bộ. Các số liệu dưới đây là kết quả của ma trận này; hai lần lặp chưa đủ để kết luận tổng quát cho mọi website.', '',
            f"Xác minh tự động trạng thái và biến thể: {summary['verification_passed']}/{len(verification)}. Kết quả kiểm tra tự động, chưa có xác nhận độc lập từ Huy, Mai hoặc Trang.", '',
            '| Cách | Lượt | Có nhãn xác minh | Phát hiện trên lỗi xuất hiện | Phát hiện trên mọi kịch bản lỗi được giao | Cảnh báo sai trên bản đúng | Có kết luận |',
            '|---|---:|---:|---:|---:|---:|---:|']
    def percent(value):
        """Hiển thị tỷ lệ hoặc trạng thái chưa có mẫu phù hợp."""
        return 'Chưa có mẫu' if value is None else f'{value:.1%}'
    for mode, values in metrics.items():
        text.append(f"| {mode} | {values['runs']} | {values['scored_runs']} | {percent(values['fault_recall'])} | {percent(values['fault_scenario_yield'])} | {percent(values['false_alarm_rate'])} | {percent(values['conclusion_rate'])} |")
    text += ['', 'Recall tính trên lỗi thực sự xuất hiện và được xác minh; lượt lỗi đã xuất hiện nhưng chưa kết luận vẫn tính bỏ sót. Tỷ lệ phát hiện trên mọi kịch bản lỗi được giao còn tính cả lượt Agent không tới điểm tiêm lỗi. Lượt chưa tiêm được lỗi giữ nhãn chưa biết, vẫn có trong kết quả, tỷ lệ đầu-cuối và tỷ lệ có kết luận.', '',
             'Token DOM được đo trên JSON nodes + evidence sau che. Đây là số đo riêng của khối DOM; không cộng nó vào usage Gemini. Usage bị thiếu giữ là chưa biết; không gán bằng 0. Chi phí tiền chưa quy đổi vì chưa xác minh bảng giá và loại quota của tài khoản.', '',
             'Ngân sách chạy thật: 6.000 token DOM và hàng rào 100.000 byte; tối đa 8 lần gọi tạo nội dung, 15 quyết định, 100 giây mỗi ca. Đo lại trên cùng snapshot ở 1.000, 3.000 và 6.000 token để kiểm tra độ nhạy. 6.000 được đặt trước khi so kết quả A/B, chưa khẳng định là trần tối ưu.', '',
             '## Tài nguyên và nguyên nhân chưa kết luận', '', '```json', json.dumps(metrics, ensure_ascii=False, indent=2), '```', '',
             '## Từng lượt chạy', '', '| Ca | Biến thể | Cách | Lặp | Nhãn | Kết luận | Lý do |', '|---|---|---|---:|---|---|---|']
    if supplemental:
        text.insert(6, f'Nhãn trong bảng phân tích lấy từ đợt xác minh bổ sung: `{supplemental}`. Đã so khớp phiên bản ứng dụng, fixture và ca. `results.json` giữ nguyên; `results.csv` có `original_label` để đối chiếu. Verdict gốc không đổi.\n')
    text += [f"| {r['case_id']} | {r['variant']} | {r['mode']} | {r['repeat']} | {r['label']} | {r['verdict']} | {r['reason']} |" for r in rows]
    document = '\n'.join(text) + '\n'
    (root / 'report.md').write_text(document, encoding='utf-8')
    (root / 'analysis.html').write_text('<meta charset="utf-8"><title>Báo cáo bước 7</title><pre style="white-space:pre-wrap;font:16px system-ui">' + html.escape(document) + '</pre>', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
