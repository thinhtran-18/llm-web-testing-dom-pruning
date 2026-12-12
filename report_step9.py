"""Xuất bảng chỉ số có mẫu số, nhãn và bằng chứng truy ngược được."""

from collections import Counter, defaultdict
import csv
import html
import json

from src.webtest.evaluation.metrics import summarize_records


def save(path, value):
    """Lưu JSON phân tích riêng, không ghi vào thư mục kết quả gốc."""
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def ratio(numerator, denominator):
    """Hiển thị cả mẫu số rỗng, không bù bằng số 0."""
    return {'numerator': numerator, 'denominator': denominator,
            'value': numerator / denominator if denominator else None,
            'reason': None if denominator else 'zero_denominator'}


def evidence_summary(rows):
    """Độ phủ theo đơn vị và tỷ lệ theo lượt có hai mẫu số khác nhau."""
    available = [r['coverage']['coverage'] for r in rows if r['coverage']['coverage']['value'] is not None]
    states = Counter(r['coverage']['missing_evidence_status'] for r in rows)
    sufficient, missing = states['SUFFICIENT'], states['MISSING']
    return {'required_evidence_coverage': ratio(sum(c['numerator'] for c in available), sum(c['denominator'] for c in available)),
            'coverage_available_attempts': len(available), 'coverage_unavailable_attempts': len(rows) - len(available),
            'unavailable_reasons': dict(Counter(r['coverage']['availability_reason'] for r in rows
                                               if r['coverage']['coverage']['value'] is None)),
            'missing_evidence_statuses': dict(states),
            'no_missing_among_confirmed_assessed': ratio(sufficient, sufficient + missing)}


def display(metric):
    """Chuỗi số đọc được luôn có tử/mẫu hoặc N/A."""
    if metric['value'] is None:
        return f"N/A ({metric['numerator']}/{metric['denominator']})"
    return f"{metric['numerator']}/{metric['denominator']} = {metric['value']:.1%}"


def export_report(out, records, manifest, pairs, unpaired):
    """Xuất từng attempt, từng nhóm và từng cặp; không gộp các cohort khác nhau."""
    # Kiểm ID toàn cục kể cả khi hai bản trùng rơi vào nhóm khác nhau.
    if len({r['attempt_id'] for r in records}) != len(records):
        raise ValueError('duplicate_attempt_id')
    save(out / 'manifest.json', manifest)
    save(out / 'records.json', records)
    label_keys = ['attempt_id', 'application_label', 'intended_label', 'expected_oracle', 'original_label',
                  'label_status', 'eligibility_reason', 'label_source', 'human_verified', 'post_audit_observed',
                  'audit_verified', 'source_path', 'source_row_index']
    # Tách nhãn khỏi bảng chỉ số để truy ngược nguồn và mức xác minh.
    save(out / 'labels.json', [{key: r[key] for key in label_keys} for r in records])
    save(out / 'pairs.json', {'pairs': pairs, 'unpaired': unpaired})
    groups, summaries, per_case = defaultdict(list), {}, {}
    for row in records:
        groups[(row['cohort'], row['stage'], row['mode'])].append(row)
    for key, rows in sorted(groups.items()):
        selected = {p[mode] for p in pairs if p['label_comparable'] for mode in ('A', 'B')}
        paired = [r for r in rows if r['attempt_id'] in selected]
        summary = summarize_records(rows)
        summary['evidence'] = evidence_summary(rows)
        summary['unique_cases'] = sorted({r['case_id'] for r in rows})
        summary['comparable_pair_subset'] = summarize_records(paired)
        summaries['/'.join(key)] = summary
        for case_id in sorted({r['case_id'] for r in rows}):
            case_rows = [r for r in rows if r['case_id'] == case_id]
            per_case['/'.join((*key, case_id))] = {**summarize_records(case_rows), 'evidence': evidence_summary(case_rows)}
    save(out / 'metrics.json', summaries)
    save(out / 'per-case.json', per_case)
    save(out / 'confusion-matrices.json', {key: value['confusion_matrix'] for key, value in summaries.items()})
    save(out / 'review-needed.json', [r for r in records if r['label_status'] in {'UNVERIFIED', 'DISPUTED'}
                                     or r['post_audit_observed'] not in {None, r['intended_label']}])
    fields = [key for key in records[0] if key != 'coverage'] if records else []
    fields += ['evidence_coverage', 'evidence_numerator', 'evidence_denominator', 'evidence_unavailable_reason',
               'oracle_reached', 'missing_evidence_status']
    with (out / 'attempts.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        for row in records:
            coverage = row['coverage']['coverage']
            writer.writerow({**row, 'evidence_coverage': coverage['value'], 'evidence_numerator': coverage['numerator'],
                             'evidence_denominator': coverage['denominator'], 'evidence_unavailable_reason': coverage['reason'],
                             'oracle_reached': row['coverage']['oracle_reached'],
                             'missing_evidence_status': row['coverage']['missing_evidence_status']})
    with (out / 'evidence-units.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['attempt_id', 'condition_id', 'target_object', 'phase', 'valid', 'reason'])
        writer.writeheader()
        for row in records:
            for unit in row['coverage']['units']:
                writer.writerow({'attempt_id': row['attempt_id'], **unit})
    lines = ['# Bước 9 — đối soát nhãn và tính chỉ số', '',
             'Phân tích hồi cứu step9-v1. Giữ nguyên dữ liệu và verdict gốc. Nhãn AUTO_OBSERVED/AUTO_REFERENCE do công cụ xác minh; chưa có xác nhận độc lập của thành viên.', '',
             f"Có {len(records)} attempt, {len(pairs)} cặp A/B cùng cấu hình đã ghi; {sum(p['label_comparable'] for p in pairs)} cặp đủ điều kiện so sánh nhãn. Cặp online chưa xác minh phiên bản deployment không thuộc tập so sánh. Không coi số attempt là số ca độc lập.", '',
             'Nhãn sạch tham chiếu chỉ được cấp khi có nguồn độc lập và fixture đã chuẩn bị. Vì vậy API lỗi sau chuẩn bị vẫn có thể là U_clean, không làm mất mẫu số bản chuẩn. Nhãn lỗi tham chiếu cần thêm xác nhận lỗi đã được kích hoạt. Bất đồng về lỗi thật giữ riêng; không suy nhãn từ verdict.', '',
             '## Bảng chỉ số theo tập dữ liệu và nhóm chạy', '',
             '| Nhóm | Lượt | Nhãn hợp lệ | TP | FP | FN | U_clean | Recall lỗi xác minh | FPR toàn bản chuẩn | Có kết luận | Phát hiện trên lượt giao lỗi | FPR có kết luận |',
             '|---|---:|---:|---:|---:|---:|---:|---|---|---|---|---|']
    for key, data in summaries.items():
        counts, metrics = data['counts'], data['metrics']
        lines.append(f"| {key} | {counts['attempts']} | {counts['labeled']} | {counts['TP']} | {counts['FP']} | {counts['FN_TOTAL']} | {counts['U_clean']} | {display(metrics['recall_verified_faults'])} | {display(metrics['FPR_all_valid_normals'])} | {display(metrics['conclusion_rate'])} | {display(metrics['fault_scenario_yield'])} | {display(metrics['FPR_decided'])} |")
    lines += ['', '## Độ phủ bằng chứng', '',
              'Đơn vị là một điều kiện–thời điểm. Danh sách là một bundle chỉ hợp lệ khi đủ tất cả giá trị/ID/proof; không đếm dòng đầu thành đủ cả danh sách. Giá trị sai kỳ vọng vẫn có thể là bằng chứng hợp lệ. Ca nhiều bước hoặc log cũ không đủ nguồn có N/A.', '',
              '| Nhóm | Đơn vị hợp lệ/cần | Có dữ liệu coverage | Không thiếu trong lượt đã xác nhận đánh giá | UNKNOWN | NOT_REACHED |',
              '|---|---|---:|---|---:|---:|']
    for key, data in summaries.items():
        ev = data['evidence']
        states = ev['missing_evidence_statuses']
        lines.append(f"| {key} | {display(ev['required_evidence_coverage'])} | {ev['coverage_available_attempts']} | {display(ev['no_missing_among_confirmed_assessed'])} | {states.get('UNKNOWN',0)} | {states.get('NOT_REACHED',0)} |")
    lines += ['', '## Tài nguyên: DOM và usage riêng', '',
              '| Nhóm | Token DOM qua các quan sát | Byte DOM | Token DOM lớn nhất | Usage Gemini biết được | Lần gọi thiếu usage | Giây runner | Giây gồm setup/hậu kiểm |',
              '|---|---:|---:|---:|---:|---:|---:|---:|']
    for key, data in summaries.items():
        res = data['resources']
        fields = ('dom_tokens_sum', 'dom_bytes_sum', 'dom_token_max', 'observed_total_tokens', 'calls_missing_usage', 'elapsed_s_sum', 'total_with_setup_s')
        values = ['N/A' if res.get(field) is None else str(round(res[field], 4)) for field in fields]
        lines.append('| ' + key + ' | ' + ' | '.join(values) + ' |')
    lines += ['', 'Token DOM cộng trên các snapshot đã lọc, có cả snapshot chỉ phục vụ Oracle; không phải token đầu vào đã tính tiền. Không cộng nó vào usage. Thời gian setup/hậu kiểm chỉ có ở nguồn đã ghi; nguồn thiếu giữ N/A. Số dòng chưa có tổng usage có trong metrics.json.', '',
              '## Cách đọc và giới hạn', '',
              '- INCONCLUSIVE trên bản chuẩn là U_clean, không phải FP và không gọi là TN đã xác nhận.',
              '- FPR_all_valid_normals dùng mọi bản chuẩn có nhãn hợp lệ; FPR_decided chỉ dùng FP + TN_PASS. Cả hai có tử/mẫu riêng trong metrics.json.',
              '- Lỗi thật không được phát hiện vẫn là FN dù thiếu bằng chứng hoặc API lỗi sau khi lỗi xuất hiện. U_fault là phần con, không cộng lại vào FN.',
              '- Gọi sai loại ONR/NLE/CRASH vẫn là TP về phát hiện lỗi; bảng phân loại và tỷ lệ đúng loại thể hiện phần sai riêng.',
              '- Ma trận gốc, bổ sung, verification, scripted và llm có bảng riêng. Rerun_of chỉ liên kết nguồn, không thay thế lượt cũ.',
              '- Lượt chưa tiêm được lỗi hoặc chưa xác minh nhãn vẫn có trong toàn attempt và tỷ lệ thực hiện kịch bản, không tự gán nhãn lỗi thật.',
              '- Tỷ lệ không thiếu bằng chứng chỉ tính trong các lượt đã xác nhận đánh giá, biết trạng thái MISSING/SUFFICIENT. UNKNOWN/NOT_REACHED được công khai, không coi là đủ.',
              '- Nhãn AUTO_REFERENCE yếu hơn hậu kiểm từng lượt, cần nhóm xem lại. Kết quả này không thay xác minh độc lập của Trang/Vân.',
              '- Usage chỉ cộng phần có số liệu; thời gian/token thiếu không bù bằng 0. Không quy đổi tiền hoặc kết luận B tốt hơn mọi website từ hai lần lặp.', '',
              'Tệp: manifest.json (hash nguồn), records.json/attempts.csv (từng lượt), labels.json, pairs.json, metrics.json, per-case.json, confusion-matrices.json, evidence-units.csv và review-needed.json.', '']
    markdown = '\n'.join(lines)
    (out / 'report.md').write_text(markdown, encoding='utf-8')
    table = ''.join('<tr data-group="' + html.escape(key, quote=True) + '"><td>' + html.escape(key) + '</td><td>'
                    + '</td><td>'.join(html.escape(str(value)) for value in
                    (data['counts']['attempts'], data['counts']['TP'], data['counts']['FP'], data['counts']['FN_TOTAL'],
                     display(data['metrics']['recall_verified_faults']), display(data['metrics']['FPR_all_valid_normals']), display(data['metrics']['fault_scenario_yield']), display(data['metrics']['FPR_decided']))) + '</td></tr>'
                    for key, data in summaries.items())
    document = ('<meta charset="utf-8"><title>Bước 9</title><style>body{font:16px system-ui;margin:32px}table{border-collapse:collapse}td,th{padding:10px;border:1px solid #ccd}pre{white-space:pre-wrap}</style>'
                '<h1>Bước 9 — nhãn và chỉ số</h1><p>Nhập tên nhóm để lọc bảng. Nhãn tự động, chưa có xác nhận độc lập của thành viên.</p><input id="filter" placeholder="Ví dụ: step8_main/llm"><table><thead><tr><th>Nhóm</th><th>Lượt</th><th>TP</th><th>FP</th><th>FN</th><th>Recall</th><th>FPR_all</th><th>Phát hiện trên lượt giao lỗi</th><th>FPR_decided</th></tr></thead><tbody>'
                + table + '</tbody></table><details><summary>Quy tắc, mẫu số và bảng coverage</summary><pre>' + html.escape(markdown)
                + '</pre></details><p><a href="attempts.csv">CSV từng lượt</a> · <a href="report.md">Báo cáo Markdown</a> · <a href="metrics.json">Chỉ số đầy đủ</a></p>'
                '<script>document.getElementById("filter").addEventListener("input",function(){const q=this.value.toLowerCase();document.querySelectorAll("tbody tr").forEach(r=>r.hidden=!r.dataset.group.toLowerCase().includes(q));});</script>')
    (out / 'summary.html').write_text(document, encoding='utf-8')
