"""Tái lập các bảng WebTest-ACE từ hai đợt đã khóa. Không gọi API hoặc sửa runs gốc."""

import argparse
from collections import Counter, defaultdict
import csv
from io import BytesIO, StringIO
import json
from pathlib import Path
from statistics import mean, quantiles
from zipfile import ZipFile

from run_step9 import ROOT, InputReader, digest, load_records, pair_records, read_sources
from src.webtest.evaluation.activation import assess_saucedemo
from src.webtest.evaluation.metrics import FAULTS, summarize_records

HOLDOUT = ROOT / 'runs/holdout/20261209T111738032267Z'
DOM = ROOT / 'runs/dom_modes/20261207T152756312817Z/results.csv'
LABELS = 'datasets/holdout/saucedemo/labels.json'
MODES = ('task_only', 'task_condition')


def labels(data):
    return {(case['case_id'], v['variant_id']): v
            for case in data['cases'] for v in case['variants']}


def load_sauce(reader):
    with ZipFile(BytesIO(reader.read(HOLDOUT / 'source.zip'))) as archive:
        locked = labels(json.loads(archive.read(LABELS)))
    updated = labels(reader.json(ROOT / LABELS))
    config = reader.json(HOLDOUT / 'configuration.json')
    signature = digest(json.dumps(config, sort_keys=True).encode())
    original = reader.json(HOLDOUT / 'eval_records.json')
    records = {r['attempt_id']: r for r in original}
    raw = reader.json(HOLDOUT / 'results.json')
    if len(records) != len(original) or len(raw) != len(records) or len(raw) != 161:
        raise ValueError('incomplete_holdout')
    out = []
    for row in raw:
        key = row['case_id'], row['variant']
        identity = '/'.join(str(row[k]) for k in ('stage', 'case_id', 'variant', 'mode', 'repeat'))
        old = records.pop(identity)
        if (row['expected_label'] != locked[key]['expected_label']
                or old['intended_label'] != row['expected_label'] or old['verdict'] != row['verdict']):
            raise ValueError('frozen_record_mismatch')
        path = HOLDOUT.joinpath(*row['directory'].replace('\\', '/').split('/'), 'events.jsonl').resolve()
        if not path.is_relative_to(HOLDOUT):
            raise ValueError('invalid_event_path')
        events = [json.loads(line) for line in reader.read(path).splitlines() if line.strip()]
        checked = assess_saucedemo(row, events, locked[key]['manual_check']['result'] == 'MATCH')
        v2 = updated[key]['expected_label']
        if (v2 in FAULTS) != (row['expected_label'] in FAULTS):
            raise ValueError('sensitivity_analysis_requires_same_fault_status')
        out.append({**old, **checked, 'record_version': 'saucedemo-audit-v2',
                    'original_label_status': old['label_status'], 'label_v2': v2,
                    'events_path': path.relative_to(ROOT).as_posix(),
                    'run_id': HOLDOUT.name, 'configuration_signature': signature,
                    'coverage': {'coverage': old['evidence_coverage'],
                                 'missing_evidence_status': old['missing_evidence_status']}})
    return out


def summarize(rows):
    result = summarize_records(rows)
    cov = [r['coverage']['coverage'] for r in rows if r['coverage']['coverage']['denominator']]
    result['coverage'] = dict(measured=len(cov), numerator=sum(c['numerator'] for c in cov),
                              denominator=sum(c['denominator'] for c in cov),
                              missing=dict(Counter(r['coverage']['coverage'].get('reason') for r in rows
                                                   if not r['coverage']['coverage']['denominator'])))
    times = [r['elapsed_s'] for r in rows if r.get('elapsed_s') is not None]
    if len(times) > 1:
        result['quartiles_s'] = quantiles(times, n=4, method='inclusive')
    if 'label_v2' in rows[0]:
        result['type_v2_correct'] = sum(r['application_label'] in FAULTS and r['verdict'] == r['label_v2']
                                        for r in rows)
    return result


def paired(rows):
    pairs, unpaired = pair_records(rows)
    if unpaired:
        raise ValueError('missing_duplicate_or_incompatible_pair')
    records = {r['attempt_id']: r for r in rows}
    totals = Counter()
    for pair in pairs:
        a, b = records[pair['A']], records[pair['B']]
        if a['intended_label'] != b['intended_label']:
            raise ValueError('pair_label_mismatch')
        if a['intended_label'] in FAULTS:
            da, db = [r['application_label'] in FAULTS and r['verdict'] in FAULTS for r in (a, b)]
            outcome = ('both' if db else 'only_A') if da else ('only_B' if db else 'neither')
            pair['outcome'] = outcome
            totals[outcome] += 1
            if pair['label_comparable']:
                totals['verified_pairs'] += 1
                totals['verified_A'] += da
                totals['verified_B'] += db
        ca, cb = (r['coverage']['coverage'] for r in (a, b))
        if ca['denominator'] and ca['denominator'] == cb['denominator']:
            totals['measured_pairs'] += 1
            totals['units'] += ca['denominator']
            totals['covered_A'] += ca['numerator']
            totals['covered_B'] += cb['numerator']
    for key in ('both', 'only_A', 'only_B', 'neither', 'verified_pairs', 'verified_A', 'verified_B'):
        totals.setdefault(key, 0)
    return dict(count=len(pairs), totals=dict(totals), pairs=pairs)


def dom_summary(reader):
    rows = list(csv.DictReader(StringIO(reader.read(DOM).decode('utf-8-sig'))))
    ratios = [int(r['regex_tokens']) / int(r['dom_tokens']) for r in rows if r['status'] == 'ok']
    return dict(attempts=len(rows), measured=len(ratios), ratio_mean=mean(ratios),
                ratio_min=min(ratios), ratio_max=max(ratios),
                excluded=[{k: r[k] for k in ('case_id', 'phase', 'mode', 'model_token_budget', 'status')}
                          for r in rows if r['status'] != 'ok'])


def report(data):
    lines = ['# WebTest-ACE — Đối soát sau khi khóa dữ liệu', '',
             'A chọn theo tác vụ. B giữ thêm bằng chứng theo điều kiện. Mỗi dòng là một nhóm LLM chính.',
             'Tỷ lệ đầu cuối dùng toàn bộ lượt được giao biến thể lỗi. Recall chỉ xét những lượt có lỗi đã xác minh.',
             'Trên AuraMart, cần xác nhận tiêm lỗi. Trên SauceDemo, cần khớp thao tác chính với đích trong bản chụp, '
             'có sự kiện thực thi và hậu kiểm khớp nhãn đã khóa. Giữ nguyên mọi kết luận của Oracle.', '',
             '| Ứng dụng | Nhánh | Đầu cuối | Recall | FPR toàn bộ | FPR có kết luận | Có kết luận | Độ phủ | Lượt đo phủ | Thiếu usage |',
             '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    reasons, pairs, coverage, resources, types = [], [], [], [], []
    for name, groups in data['apps'].items():
        for tag, mode in zip('AB', MODES):
            group = groups['llm/' + mode]
            m, c, r = group['metrics'], group['coverage'], group['resources']
            ratios = [f"{m[k]['numerator']}/{m[k]['denominator']}" for k in
                      ('fault_scenario_yield', 'recall_verified_faults', 'FPR_all_valid_normals',
                       'FPR_decided', 'conclusion_rate')]
            lines.append(f"| {name} | {tag} | " + ' | '.join(ratios) +
                         f" | {c['numerator']}/{c['denominator']} | {c['measured']}/{group['counts']['attempts']} | {r['calls_missing_usage']} |")
            reasons.append(f"- {name} {tag} — " + ', '.join(f"{k} ({n})" for k, n in group['operational_reasons'].items()))
            q1, median, q3 = group['quartiles_s']
            resources.append(f"| {name} {tag} | {r['dom_tokens_sum']} | {r['observed_total_tokens']} | "
                             f"{r['elapsed_s_sum']:.2f} | {median:.2f} | {q1:.2f}–{q3:.2f} |")
            coverage.append(f"- {name} {tag} — " + ', '.join(f"{k} ({n})" for k, n in c['missing'].items()))
        for key, group in groups.items():
            if 'type_v2_correct' in group:
                counts = group['counts']
                types.append(f"| {key} | {counts['correct_fault_type']}/{counts['TP']} | "
                             f"{group['type_v2_correct']}/{counts['TP']} |")
        t = groups['paired_llm']['totals']
        coverage.append(f"- {name} có {t['measured_pairs']} cặp cùng đo được với số đơn vị bằng nhau. "
                        f"A giữ {t['covered_A']}/{t['units']} và B giữ {t['covered_B']}/{t['units']}.")
        pairs.append(f"| {name} | " + ' | '.join(str(t[k]) for k in ('both', 'only_A', 'only_B', 'neither',
                     'verified_pairs', 'verified_A', 'verified_B')) + ' |')
    lines.extend(['', '## Cặp được giao biến thể lỗi', '',
                  '| Ứng dụng | Cả hai | Chỉ A | Chỉ B | Cả hai bỏ sót | Cặp xác minh cả hai | A phát hiện trong cặp xác minh | B phát hiện trong cặp xác minh |',
                  '|---|---:|---:|---:|---:|---:|---:|---:|', *pairs, '',
                  'Ghép theo đợt, cấu hình, kịch bản và lần lặp. Hai lần lặp của một biến thể không phải hai lỗi độc lập.',
                  '', '## Độ phủ và lý do thiếu dữ liệu', '', *coverage,
                  '', '## Tài nguyên từng nhóm LLM', '',
                  '| Nhóm | Token DOM | Token API ghi nhận | Tổng (s) | Trung vị (s) | Q1–Q3 (s) |',
                  '|---|---:|---:|---:|---:|---:|', *resources, '',
                  'Thời gian gồm cả chờ và dừng sớm. Các lần thiếu usage không được ước lượng.',
                  '', '## Phân loại đúng trên TP của SauceDemo', '',
                  '| Nhóm | Nhãn khóa | Nhãn v2 |', '|---|---:|---:|', *types,
                  '', 'Hai bộ nhãn dùng chung kết luận gốc và điều kiện đưa vào phân tích. Nhãn v2 chỉ dùng để khảo sát độ nhạy.',
                  '', '## Nguyên nhân chưa có kết luận', '', *reasons, '',
                  '## Lượt được giao biến thể lỗi nằm ngoài Recall', ''])
    lines.extend(f"- {row['attempt_id']} — {row['eligibility_reason']} ({row['reason']})" for row in data['excluded'])
    lines.extend(['', '## Tái lập', '', 'Chạy `python replay_paper.py --output runs/paper/review` tại gốc dự án.',
                  'Thư mục đầu ra phải mới. Tệp audit.json lưu kết quả từng nhóm, các cặp, độ nhạy theo nhãn và mã băm nguồn.',
                  'Tệp attempts.csv cho phép truy ngược từng lượt. Phân tích chính tách riêng đợt bổ sung TT-03 và không gộp AuraMart trực tuyến.'])
    return '\n'.join(lines) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    out = parser.parse_args().output
    reader = InputReader()
    aura, inventory = load_records(reader, read_sources(reader, ROOT / 'docs/final-sources-gd4.json'))
    sauce = load_sauce(reader)
    if len(aura) != 89 or not all(i['plan_fully_represented'] for i in inventory):
        raise ValueError('incomplete_auramart')
    data = {'method': 'retrospective-v2', 'apps': {}, 'dom': dom_summary(reader), 'excluded': []}
    for name, rows in [('AuraMart', [r for r in aura if r['cohort'] == 'auramart_local_3k_main']),
                       ('SauceDemo', sauce)]:
        groups = defaultdict(list)
        for row in rows:
            groups[row['stage'] + '/' + row['mode']].append(row)
            if row['intended_label'] in FAULTS and row['application_label'] is None:
                data['excluded'].append({k: row[k] for k in ('attempt_id', 'eligibility_reason', 'reason')})
        app = data['apps'][name] = {k: summarize(v) for k, v in groups.items()}
        app['paired_llm'] = paired([r for r in rows if r['stage'] == 'llm'])
    data['inputs'] = [{**f, 'path': Path(f['path']).as_posix()} for f in reader.files.values()]
    data['analysis_sha256'] = {p.relative_to(ROOT).as_posix(): digest(p.read_bytes()) for p in
                               [Path(__file__).resolve(), ROOT / 'run_step9.py', ROOT / 'report_step7.py',
                                ROOT / 'src/webtest/runner/loop.py', *sorted((ROOT / 'src/webtest/evaluation').glob('*.py'))]}
    if not reader.verify():
        raise ValueError('source_changed')
    out.mkdir(parents=True, exist_ok=False)
    (out / 'audit.json').write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    (out / 'report.md').write_text(report(data), encoding='utf-8')
    fields = ('attempt_id', 'cohort', 'intended_label', 'application_label', 'label_v2', 'verdict', 'reason',
              'primary_requested', 'fault_injected', 'prepared', 'eligibility_reason', 'label_status',
              'elapsed_s', 'calls_missing_usage', 'events_path')
    with (out / 'attempts.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(aura + sauce)
    print(out / 'report.md')


if __name__ == '__main__':
    main()
