"""Phân tích hồi cứu bước 7–8 bằng nhãn có nguồn; không gọi Gemini hoặc trình duyệt."""

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import hashlib
from io import BytesIO
import json
from pathlib import Path
import zipfile

from report_step7 import resource_totals
from src.webtest.evaluation.records import normalize_record
from src.webtest.evaluation.evidence import measure_evidence

ROOT = Path(__file__).resolve().parent
SOURCES = [
    {'path': 'runs/step7/20261203T154248960740Z', 'adapter': 'step7', 'cohort': 'step7_main',
     'reference': 'runs/step7/20261203T154940843772Z', 'planned': {'llm': 36}},
    {'path': 'runs/step8/20261203T171610367744Z', 'adapter': 'step8', 'cohort': 'step8_main',
     'planned': {'verification': 12, 'scripted': 24, 'llm': 48}},
    {'path': 'runs/step8/20261204T014722943112Z', 'adapter': 'step8', 'cohort': 'step8_supp_last_row',
     'planned': {'verification': 1, 'llm': 4}, 'supplement_of': '20261203T171610367744Z'},
    {'path': 'runs/step8/20261204T014940087172Z', 'adapter': 'step8', 'cohort': 'step8_supp_empty',
     'planned': {'verification': 1, 'llm': 4}, 'supplement_of': '20261203T171610367744Z'}]
CASE_FILES = {name: name.lower() + '-auramart.json' for name in ('DN-01', 'GH-02', 'TT-03', 'GH-06', 'TK-03')}


def digest(data):
    """Nhận diện chính nội dung được đọc thay vì chỉ tên tệp."""
    return hashlib.sha256(data).hexdigest()


def contained(root, relative):
    """Không cho đường dẫn trong log thoát khỏi thư mục nguồn được chọn."""
    path = (root / str(relative).replace('\\', '/')).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError('source_path_outside_run')
    return path


class InputReader:
    """Ghi hash mọi tệp đọc và kiểm lại khi kết thúc để bảo toàn nguồn."""

    def __init__(self):
        """Giữ danh mục đầu vào duy nhất của đợt phân tích."""
        self.files = {}

    def read(self, path):
        """Đọc dữ liệu và phát hiện thay đổi trong lúc tính."""
        path = Path(path).resolve()
        data = path.read_bytes()
        info = {'path': str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
                'sha256': digest(data), 'bytes': len(data)}
        if path in self.files and self.files[path] != info:
            raise ValueError('input_changed_during_analysis')
        self.files[path] = info
        return data

    def json(self, path):
        """Đọc JSON UTF-8 và ghi nhận nguồn."""
        return json.loads(self.read(path).decode('utf-8-sig'))

    def verify(self):
        """Kiểm tệp nguồn không bị sửa bởi phân tích hoặc tiến trình khác."""
        return all(digest(path.read_bytes()) == info['sha256'] for path, info in self.files.items())


def read_sources(reader, path):
    """Đọc danh mục nguồn tường minh và giới hạn đường dẫn trong runs."""
    sources = reader.json(path)
    if not isinstance(sources, list) or not sources:
        raise ValueError('invalid_source_manifest')
    for spec in sources:
        if not isinstance(spec, dict) or spec.get('adapter') not in {'step7', 'step8'}:
            raise ValueError('invalid_source_manifest')
        if not isinstance(spec.get('cohort'), str) or not spec['cohort'].strip():
            raise ValueError('invalid_source_manifest')
        planned = spec.get('planned')
        if not isinstance(planned, dict) or not planned or any(
                stage not in {'verification', 'scripted', 'llm'} or type(count) is not int or count < 0
                for stage, count in planned.items()):
            raise ValueError('invalid_source_manifest')
        for key in ('path', 'reference'):
            if key == 'reference' and spec['adapter'] == 'step8' and key not in spec:
                continue
            value = spec.get(key)
            if not isinstance(value, str) or not value or not (ROOT / value).resolve().is_relative_to((ROOT / 'runs').resolve()):
                raise ValueError('invalid_source_path')
    return sources


def case_from_source(reader, directory, config, case_id):
    """Dùng ca đúng phiên bản trong ZIP, hoặc tệp hiện tại nếu khớp hash bước 7."""
    name = 'datasets/cases/' + CASE_FILES[case_id]
    hashes = {key.replace('\\', '/'): value for key, value in config['files_sha256'].items()}
    archive = directory / 'source.zip'
    if archive.exists():
        # Mở đúng nội dung ZIP đã ghi hash để ca và manifest dùng cùng một nguồn.
        with zipfile.ZipFile(BytesIO(reader.read(archive))) as bundle:
            data = bundle.read(name)
    else:
        data = reader.read(ROOT / name)
    if digest(data) != hashes.get(name):
        raise ValueError('case_version_mismatch')
    return json.loads(data)


def compatible_reference(base, reference):
    """Không dùng nhãn của app/fixture khác phiên bản để sửa nhãn cũ."""
    if base.get('target_environment') == 'online' or reference.get('target_environment') == 'online':
        raise ValueError('reference_app_version_unverified')
    if base.get('app_source_sha256') != reference.get('app_source_sha256'):
        raise ValueError('reference_app_version_mismatch')
    expected = {k.replace('\\', '/'): v for k, v in reference['files_sha256'].items()}
    for name, value in base['files_sha256'].items():
        key = name.replace('\\', '/')
        if key.startswith(('demo/', 'datasets/')) and expected.get(key) != value:
            raise ValueError('reference_fixture_version_mismatch')


def signature(config, case):
    """Ghép A/B theo mã, mô hình và tài nguyên chung, không theo kết quả đẹp."""
    selected = {key: config.get(key) for key in ('model', 'prompt_version', 'byte_limit', 'dom_token_budget',
                'max_calls', 'max_decisions', 'case_timeout_s', 'versions', 'app_source_sha256', 'files_sha256',
                'target_environment', 'base_url', 'application_revision', 'revision_source')}
    selected['case'] = case
    return digest(json.dumps(selected, ensure_ascii=False, sort_keys=True).encode())


def scheduled_inventory(rows, stages, scenarios, repetitions):
    """Đối chiếu từng ô lịch chạy, không chỉ đối chiếu tổng số dòng."""
    expected = set()
    for stage in stages:
        for case_id, variant in scenarios:
            for repeat in range(1, (repetitions if stage == 'llm' else 1) + 1):
                for mode in (('integration',) if stage == 'verification' else ('task_only', 'task_condition')):
                    expected.add((stage, case_id, variant, mode, repeat))
    actual = {(r.get('stage', 'llm'), r['case_id'], r.get('variant', 'none'), r['mode'], r.get('repeat', 1)) for r in rows}
    return {'expected_slots': len(expected), 'recorded_slots': len(actual),
            'missing_slots': sorted(expected - actual), 'unexpected_slots': sorted(actual - expected),
            'fully_represented': expected == actual}


def check_cohort(cohorts, cohort, config, run_id):
    """Không gộp các deployment online chưa kiểm chứng vào cùng bảng."""
    environment = (config.get('target_environment', 'local'), config.get('base_url'))
    identity = (*environment, run_id if environment[0] == 'online' else None)
    if cohort in cohorts and cohorts[cohort] != identity:
        raise ValueError('cohort_environment_mismatch')
    cohorts[cohort] = identity


def load_records(reader, sources):
    """Hai adapter giữ riêng nhãn ứng dụng, kỳ vọng Oracle và từng attempt."""
    records, inventory, cohort_environments = [], [], {}
    for spec in sources:
        directory = ROOT / spec['path']
        config = reader.json(directory / 'configuration.json')
        check_cohort(cohort_environments, spec['cohort'], config, directory.name)
        rows = reader.json(directory / 'results.json')
        refs = {}
        if spec['adapter'] == 'step7':
            ref_root = ROOT / spec['reference']
            ref_config = reader.json(ref_root / 'configuration.json')
            if directory.resolve() != ref_root.resolve() or config.get('target_environment') != 'online':
                compatible_reference(config, ref_config)
            for ref in reader.json(ref_root / 'verification.json'):
                refs[(ref['case_id'], ref['variant'])] = {'verified': ref['verified'], 'application_label': ref['observed'],
                    'path': str((ref_root / 'verification.json').relative_to(ROOT))}
        else:
            for ref in rows:
                if ref['stage'] == 'verification':
                    refs[(ref['case_id'], ref['variant'])] = {'verified': ref.get('audit_verified') is True,
                        'application_label': ref.get('application_observed'),
                        'path': str((directory / 'results.json').relative_to(ROOT)) + '#verification:' + ref['case_id'] + ':' + ref['variant']}
        identities = set()
        cases_and_signatures = {}
        for index, row in enumerate(rows):
            case_id = row['case_id']
            # Mọi lần lặp và biến thể của một ca trong cùng nguồn dùng chung cấu hình và hash.
            if case_id not in cases_and_signatures:
                case = case_from_source(reader, directory, config, case_id)
                cases_and_signatures[case_id] = (case, signature(config, case))
            case, configuration_signature = cases_and_signatures[case_id]
            event_path = contained(directory, row['directory']) / 'events.jsonl'
            events = [json.loads(line) for line in reader.read(event_path).decode('utf-8').splitlines()] if event_path.exists() else []
            record = normalize_record(row, adapter=spec['adapter'], run_id=directory.name, cohort=spec['cohort'],
                         config=config, reference=refs.get((case_id, row.get('variant', 'none'))), events=events,
                         source_path=str((directory / 'results.json').relative_to(ROOT)), row_index=index)
            if record['attempt_id'] in identities:
                raise ValueError('duplicate_attempt_in_source')
            identities.add(record['attempt_id'])
            record['configuration_signature'] = configuration_signature
            # Deployment online chưa được xác minh độc lập nên không dùng để ghép cặp nhãn.
            record['revision_controlled'] = config.get('target_environment') != 'online'
            record['events_path'] = str(event_path.relative_to(ROOT)) if event_path.exists() else None
            record['coverage'] = measure_evidence(case, events, row)
            record['source_row_sha256'] = digest(json.dumps(row, ensure_ascii=False, sort_keys=True).encode())
            resource = resource_totals(events)
            for key in ('observed_input_tokens', 'observed_output_tokens', 'observed_total_tokens', 'calls_missing_usage'):
                record[key] = resource[key] if record['stage'] == 'llm' else None
            measured_dom = [e['pruning'].get('dom_tokens') for e in events if e.get('event') == 'observation'
                            and type(e.get('pruning', {}).get('dom_tokens')) is int]
            record['dom_tokens_sum'] = sum(measured_dom) if measured_dom else None
            record['dom_token_max'] = max(measured_dom) if measured_dom else None
            record['dom_bytes_sum'] = resource['dom_bytes_sum'] if resource['observations'] else None
            record['observations'] = resource['observations']
            record['supplement_of'] = spec.get('supplement_of')
            records.append(record)
        actual = dict(Counter(r.get('stage', 'llm') for r in rows))
        scenarios = list(refs) if spec['adapter'] == 'step7' else [(c[0], c[1]) for c in config['scenarios']]
        inventory.append({'run_id': directory.name, 'cohort': spec['cohort'], 'planned_by_stage': spec['planned'],
                          'recorded_by_stage': actual, 'plan_fully_represented': actual == spec['planned'],
                          'schedule': scheduled_inventory(rows, spec['planned'], scenarios, config['repetitions']),
                          'setup_failed': sum(r.get('reason') == 'setup_or_audit_error' for r in rows)})
    primary = {(r['run_id'], r['stage'], r['case_id'], r['variant'], r['mode'], r['repeat']): r['attempt_id'] for r in records}
    for record in records:
        if record['supplement_of']:
            record['rerun_of'] = primary.get((record['supplement_of'], record['stage'], record['case_id'],
                                             record['variant'], record['mode'], record['repeat']))
    return records, inventory


def pair_records(records):
    """Không bù cặp thiếu bằng lượt của ca, phiên bản hoặc lần lặp khác."""
    buckets = defaultdict(list)
    unpaired = []
    for record in records:
        if record['mode'] not in {'task_only', 'task_condition'}:
            continue
        key = (record['cohort'], record['run_id'], record['stage'], record['case_id'], record['variant'], record['repeat'])
        buckets[key].append(record)
    pairs = []
    for key, group in buckets.items():
        if len(group) != 2 or {r['mode'] for r in group} != {'task_only', 'task_condition'}:
            unpaired.append({'key': key, 'reason': 'missing_or_duplicate_mode', 'attempt_ids': [r['attempt_id'] for r in group]})
            continue
        a = next(r for r in group if r['mode'] == 'task_only')
        b = next(r for r in group if r['mode'] == 'task_condition')
        if a['configuration_signature'] != b['configuration_signature']:
            unpaired.append({'key': key, 'reason': 'configuration_mismatch', 'attempt_ids': [a['attempt_id'], b['attempt_id']]})
            continue
        controlled = a.get('revision_controlled', True) and b.get('revision_controlled', True)
        eligible = controlled and a['application_label'] is not None and a['application_label'] == b['application_label']
        pairs.append({'key': key, 'A': a['attempt_id'], 'B': b['attempt_id'], 'label_comparable': eligible,
                      'reason': 'same_verified_label' if eligible else ('deployment_revision_uncontrolled' if not controlled
                                                                         else 'unverified_or_disagreeing_label')})
    return pairs, unpaired


def finalize_manifest(out, manifest, reader):
    """Chỉ đóng dấu hoàn thành sau kiểm cuối; lỗi xuất không để trạng thái thành công giả."""
    if not reader.verify():
        raise ValueError('input_changed_after_export')
    completed = {**manifest, 'source_inputs_unchanged': True, 'analysis_status': 'COMPLETE'}
    temporary = out / 'manifest.tmp'
    temporary.write_text(json.dumps(completed, ensure_ascii=False, indent=2), encoding='utf-8')
    temporary.replace(out / 'manifest.json')


def main():
    """Kiểm nguồn, chuẩn hóa, kiểm schema và xuất phân tích không sửa dữ liệu cũ."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--sources', type=Path, help='Danh mục JSON các nguồn; mặc định dùng tập lịch sử.')
    args = parser.parse_args()
    out = args.output or ROOT / 'runs/evaluation' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True, exist_ok=False)
    reader = InputReader()
    for name in ('docs/quy-tac-danh-gia.md', 'docs/phieu-doi-soat-buoc-9.md'):
        reader.read(ROOT / name)
    sources = read_sources(reader, args.sources) if args.sources else SOURCES
    records, inventory = load_records(reader, sources)
    from jsonschema import Draft202012Validator
    schema = reader.json(ROOT / 'contracts/evaluation-record.schema.json')
    validator = Draft202012Validator(schema)
    for record in records:
        validator.validate(record)
    pairs, unpaired = pair_records(records)
    from report_step9 import export_report
    if not reader.verify():
        raise ValueError('input_integrity_failed')
    manifest = {'analysis_version': 'step9-v1', 'method': 'retrospective', 'created_utc': datetime.now(timezone.utc).isoformat(),
                'sources': sources, 'inventory': inventory, 'files': list(reader.files.values()),
                'source_inputs_unchanged': False, 'analysis_status': 'IN_PROGRESS',
                'analysis_source_sha256': {str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in
                    [ROOT / 'run_step9.py', ROOT / 'report_step9.py', *sorted((ROOT / 'src/webtest/evaluation').glob('*.py'))]}}
    export_report(out, records, manifest, pairs, unpaired)
    finalize_manifest(out, manifest, reader)
    print(json.dumps({'report': str(out), 'records': len(records), 'pairs': len(pairs), 'unpaired': len(unpaired),
                      'source_inputs_unchanged': True}, ensure_ascii=False))


if __name__ == '__main__':
    main()
