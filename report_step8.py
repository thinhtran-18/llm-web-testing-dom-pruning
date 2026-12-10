"""Báo cáo Oracle theo đáp án định trước và trạng thái hậu kiểm độc lập."""

import argparse
from collections import Counter
import csv
import html
import json
from pathlib import Path
import statistics


def oracle_metrics(rows):
    """Tách đúng đáp án, sai có kết luận và chưa xác minh được kịch bản."""
    verified = [r for r in rows if r.get('audit_verified')]
    return {'assigned': len(rows), 'verified_scenarios': len(verified),
            'expected_matches': sum(r['verdict'] == r['expected_oracle'] for r in verified),
            'incorrect_decisive': sum(r['verdict'] != r['expected_oracle'] and r['verdict'] != 'INCONCLUSIVE' for r in verified),
            'verdicts': dict(Counter(r['verdict'] for r in rows)),
            'inconclusive_reasons': dict(Counter(r.get('reason') for r in rows if r['verdict'] == 'INCONCLUSIVE'))}


def write_report(directory):
    """Đọc tệp gốc, tạo JSON/CSV/Markdown/HTML mà không sửa verdict."""
    root = Path(directory)
    rows = json.loads((root / 'results.json').read_text('utf-8'))
    config = json.loads((root / 'configuration.json').read_text('utf-8'))
    groups = {}
    for stage, mode in sorted({(r['stage'], r['mode']) for r in rows}):
        selected = [r for r in rows if r['stage'] == stage and r['mode'] == mode]
        metrics = oracle_metrics(selected)
        resources = {}
        for field in ('observed_input_tokens', 'observed_output_tokens', 'observed_total_tokens', 'calls_missing_usage',
                      'generate_calls', 'count_calls', 'elapsed_s', 'total_with_setup_s'):
            values = [r[field] for r in selected if isinstance(r.get(field), (int, float))]
            resources[field] = sum(values) if values else None
        durations = [r['elapsed_s'] for r in selected if isinstance(r.get('elapsed_s'), (int, float))]
        resources['median_runner_s'] = statistics.median(durations) if durations else None
        if stage != 'llm':
            resources['calls_missing_usage'] = None  # Không gọi Gemini nên usage không áp dụng.
        groups[stage + ':' + mode] = {**metrics, 'resources': resources}
    # Các tệp tổng hợp nằm cạnh log; giữ results.json để có thể phân tích lại.
    (root / 'analysis.json').write_text(json.dumps(groups, ensure_ascii=False, indent=2), encoding='utf-8')
    keys = ['stage', 'case_id', 'variant', 'mode', 'repeat', 'expected_oracle', 'verdict', 'reason',
            'application_observed', 'audit_verified', 'matches_expected', 'elapsed_s', 'total_with_setup_s',
            'generate_calls', 'count_calls', 'observed_total_tokens', 'calls_missing_usage', 'directory']
    with (root / 'results.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=keys, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)
    lines = ['# Kết quả bước 8 — kiểm tra Oracle', '',
             'Kết luận gốc ở `results.json`; hậu kiểm trạng thái thực tế được lưu riêng trong từng dòng. Người thực hiện: Codex. Chưa có xác nhận của chính Huy, Mai hoặc Trang.', '',
             f"Mô hình `{config['model']}`, prompt `{config['prompt_version']}`. DOM có trần {config['dom_token_budget']} token và hàng rào {config['byte_limit']} byte. Các lượt scripted không dùng Gemini để ra quyết định; đo token Gemini chỉ áp dụng lượt LLM.", '',
             '| Nhóm | Lượt | Kịch bản xác minh được | Đúng đáp án | Sai có kết luận |', '|---|---:|---:|---:|---:|']
    for group, metrics in groups.items():
        lines.append(f"| {group} | {metrics['assigned']} | {metrics['verified_scenarios']} | {metrics['expected_matches']} | {metrics['incorrect_decisive']} |")
    lines += ['', 'Nhóm verification dùng thao tác viết sẵn và DOM đầy đủ có giới hạn để kiểm riêng logic Oracle. Nhóm scripted dùng cùng thao tác nhưng qua bộ lọc A/B. Nhóm llm đánh giá cả hệ thống, có thể thất bại vì API hoặc Agent. Không gộp ba nhóm để báo độ đúng của Oracle.', '',
              'FILTERED là biến thể làm mất bằng chứng: ứng dụng vẫn đúng nhưng Oracle cần trả INCONCLUSIVE. LAST_ROW_WRONG chỉ sửa tên danh mục hiển thị của dòng cuối; không tuyên bố dữ liệu danh mục trên máy chủ bị thay đổi. EMPTY_RESULTS là phản hồi rỗng đã tải xong, còn tải dở/ẩn/xuất hiện được kiểm bằng Chromium ngoại tuyến và đồng hồ mô phỏng.', '',
              'Usage thiếu được giữ chưa biết. Token tổng có số liệu không phản ánh đầy đủ các lần gọi lỗi; chưa quy đổi thành tiền. Các lượt bất đồng/chưa xác minh vẫn có trong bảng.', '',
              '## Từng lượt', '', '| Nhóm | Ca | Biến thể | Cách | Lặp | Đáp án | Kết luận | Audit | Lý do |', '|---|---|---|---|---:|---|---|---|---|']
    for row in rows:
        lines.append('| ' + ' | '.join(str(row.get(k)) for k in
                     ('stage', 'case_id', 'variant', 'mode', 'repeat', 'expected_oracle', 'verdict', 'audit_verified', 'reason')) + ' |')
    lines += ['', '## Tài nguyên và nguyên nhân', '', '```json', json.dumps(groups, ensure_ascii=False, indent=2), '```', '']
    markdown = '\n'.join(lines)
    (root / 'report.md').write_text(markdown, encoding='utf-8')
    table_rows = ''.join('<tr>' + ''.join('<td>' + html.escape(str(r.get(k))) + '</td>' for k in
                        ('stage', 'case_id', 'variant', 'mode', 'repeat', 'expected_oracle', 'verdict', 'audit_verified', 'reason')) + '</tr>' for r in rows)
    document = ('<meta charset="utf-8"><title>Bước 8 — Oracle</title><style>body{font:16px system-ui;margin:28px}td,th{padding:8px;border:1px solid #ccd}table{border-collapse:collapse}</style>'
                '<h1>Kết quả bước 8 — Oracle</h1><p>Đáp án và hậu kiểm giữ riêng kết luận gốc. Nhãn do công cụ xác minh; chưa có xác nhận độc lập của thành viên.</p><pre>'
                + html.escape(json.dumps(groups, ensure_ascii=False, indent=2)) + '</pre><table><tr><th>Nhóm</th><th>Ca</th><th>Biến thể</th><th>Cách</th><th>Lặp</th><th>Đáp án</th><th>Kết luận</th><th>Audit</th><th>Lý do</th></tr>' + table_rows + '</table>')
    (root / 'summary.html').write_text(document, encoding='utf-8')
    return document


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    write_report(parser.parse_args().directory)
