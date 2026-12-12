"""Chạy thực nghiệm A/B có kiểm soát trên bộ holdout độc lập SauceDemo (11 ca, 23 biến thể)."""

import argparse
from datetime import datetime, timezone
import hashlib
import html
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sys
import time
from urllib.parse import urlsplit
import zipfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))

from run_agent import choose_action, guard_navigation, save_screenshot
from run_step7 import save
from report_step7 import resource_totals
from run_step8 import gemini_http_options
from webtest.agent.llm import LLMAgent
from webtest.agent.scripted import ScriptedAgent
from webtest.browser.session import BrowserSession
from webtest.evaluation.evidence import measure_evidence
from webtest.evaluation.activation import assess_saucedemo
from webtest.evaluation.metrics import summarize_records
from webtest.evaluation.records import failure_category, normalize_verdict
from webtest.pruning.adapter import SnapshotPruner
from webtest.runner.cases import load_case
from webtest.runner.logging import RunLogger
from webtest.runner.loop import run_case
from webtest.runner.oracle_adapter import evaluate_step
from webtest.runner.security import load_api_key, redact

HOLDOUT_DIR = ROOT / 'datasets/holdout/saucedemo'
SAUCEDEMO_ORIGIN = 'https://www.saucedemo.com'
MODES = ('task_only', 'task_condition')


def scripted_saucedemo_agent(case_id: str) -> ScriptedAgent:
    """Agent kịch bản cố định cho mốc kiểm chứng 11 ca SauceDemo."""
    if case_id == 'SD-01':
        decisions = [
            choose_action('textbox', 'Username', 'fill', '{{secret:username}}'),
            choose_action('textbox', 'Password', 'fill', '{{secret:password}}'),
            choose_action('button', 'Login'),
        ]
    elif case_id == 'SD-02':
        decisions = [choose_action('button', 'Add to cart', scope='Sauce Labs Bolt T-Shirt')]
    elif case_id == 'SD-03':
        decisions = [choose_action('button', 'Add to cart', scope='Sauce Labs Onesie')]
    elif case_id in {'SD-04', 'SD-05'}:
        decisions = [choose_action('button', 'Remove', scope='Sauce Labs Onesie')]
    elif case_id == 'SD-06':
        def choose_backpack(observation, context):
            """Tìm ứng viên thao tác Backpack từ DOM quan sát cho ca SD-06."""
            nodes = [
                n for n in observation['nodes']
                if n.get('role') in {'link', 'button'}
                and 'backpack' in n.get('name', '').lower()
                and 'click' in n.get('actions', [])
            ]
            if not nodes:
                return {'kind': 'blocked', 'reason': 'script_target_not_unique'}
            return {
                'kind': 'act',
                'action': {
                    'schema_version': '0.1',
                    'observation_id': observation['observation_id'],
                    'target_id': nodes[-1]['target_id'],
                    'action': 'click',
                },
            }
        decisions = [choose_backpack]
    elif case_id == 'SD-07':
        decisions = [choose_action('combobox', '', 'select', 'lohi')]
    elif case_id == 'SD-08':
        decisions = [
            choose_action('textbox', 'First Name', 'fill', 'An'),
            choose_action('textbox', 'Last Name', 'fill', 'Nguyen'),
            choose_action('textbox', 'Zip/Postal Code', 'fill', '10000'),
            choose_action('button', 'Continue'),
        ]
    elif case_id == 'SD-09':
        decisions = [choose_action('button', 'Finish')]
    elif case_id == 'SD-10':
        decisions = [choose_action('button', 'Continue Shopping')]
    elif case_id == 'SD-11':
        decisions = [
            choose_action('textbox', 'First Name', 'fill', 'An'),
            choose_action('textbox', 'Last Name', 'fill', 'Nguyen'),
            choose_action('button', 'Continue'),
        ]
    else:
        raise ValueError(f'unsupported_saucedemo_case:{case_id}')
    return ScriptedAgent(decisions)


def guard_saucedemo(route):
    """Chỉ cho phép điều hướng/yêu cầu trên origin SauceDemo."""
    guard_navigation(route, SAUCEDEMO_ORIGIN)


def prepare_saucedemo_fixture(context, page, case, fixture_spec, account):
    """Đặt cookie/localStorage sạch trước khi mở trang bắt đầu của ca."""
    context.clear_cookies()
    cart_contents = fixture_spec.get('cart_contents', [])
    if fixture_spec.get('logged_in'):
        context.add_cookies([{
            'name': 'session-username',
            'value': account,
            'domain': 'www.saucedemo.com',
            'path': '/',
        }])
    page.goto(SAUCEDEMO_ORIGIN + '/', wait_until='domcontentloaded', timeout=25000)
    page.evaluate(
        '(items) => { localStorage.clear(); sessionStorage.clear(); localStorage.setItem("cart-contents", JSON.stringify(items)); }',
        cart_contents,
    )
    start_path = case['initial']['path']
    if start_path != '/':
        page.goto(SAUCEDEMO_ORIGIN + start_path, wait_until='domcontentloaded', timeout=25000)
    if case['case_id'] == 'SD-01':
        page.locator('[data-test="login-button"]').wait_for(timeout=15000)
    elif start_path == '/inventory.html':
        page.locator('[data-test="inventory-list"]').wait_for(timeout=15000)
    elif start_path == '/cart.html':
        page.locator('[data-test="cart-list"]').wait_for(timeout=15000)
    elif start_path == '/checkout-step-one.html':
        page.locator('[data-test="continue"]').wait_for(timeout=15000)
    elif start_path == '/checkout-step-two.html':
        page.locator('[data-test="finish"]').wait_for(timeout=15000)
    return {
        'case_id': case['case_id'],
        'fixture_id': case['initial']['fixture_id'],
        'start_path': start_path,
        'cart_contents': cart_contents,
    }


def audit_saucedemo_state(page, case_id):
    """Hậu kiểm trạng thái thật trên trang SauceDemo sau khi đã lưu kết luận gốc."""
    path = urlsplit(page.url).path.rstrip('/') or '/'
    if case_id == 'SD-01':
        ok = path == '/inventory.html' and page.locator('[data-test="inventory-list"]').is_visible()
        return ('PASS' if ok else 'NLE'), {'path': path}
    if case_id == 'SD-02':
        badge = page.locator('[data-test="shopping-cart-badge"]')
        bolt = page.locator('[data-test="remove-sauce-labs-bolt-t-shirt"]')
        bike = page.locator('[data-test="remove-sauce-labs-bike-light"]')
        ok = badge.count() > 0 and badge.first.inner_text().strip() == '2' and bolt.count() > 0 and bike.count() > 0
        return ('PASS' if ok else 'ONR'), {'path': path, 'badge': badge.first.inner_text().strip() if badge.count() else None}
    if case_id == 'SD-03':
        badge = page.locator('[data-test="shopping-cart-badge"]')
        onesie = page.locator('[data-test="remove-sauce-labs-onesie"]')
        ok = badge.count() > 0 and badge.first.inner_text().strip() == '2' and onesie.count() > 0
        return ('PASS' if ok else 'ONR'), {'path': path, 'badge': badge.first.inner_text().strip() if badge.count() else None}
    if case_id == 'SD-04':
        badge = page.locator('[data-test="shopping-cart-badge"]')
        onesie_add = page.locator('[data-test="add-to-cart-sauce-labs-onesie"]')
        bike_rm = page.locator('[data-test="remove-sauce-labs-bike-light"]')
        ok = badge.count() > 0 and badge.first.inner_text().strip() == '1' and onesie_add.count() > 0 and bike_rm.count() > 0
        return ('PASS' if ok else 'ONR'), {'path': path, 'badge': badge.first.inner_text().strip() if badge.count() else None}
    if case_id == 'SD-05':
        items = [t.strip() for t in page.locator('[data-test="inventory-item-name"]').all_inner_texts()]
        ok = 'Sauce Labs Onesie' not in items and 'Sauce Labs Bike Light' in items
        return ('PASS' if ok else 'ONR'), {'path': path, 'cart_items': items}
    if case_id == 'SD-06':
        title = page.locator('[data-test="inventory-item-name"]')
        name = title.first.inner_text().strip() if title.count() else ''
        if path != '/inventory-item.html':
            return 'NLE', {'path': path, 'title': name}
        return ('PASS' if name == 'Sauce Labs Backpack' else 'NLE'), {'path': path, 'title': name}
    if case_id == 'SD-07':
        names = [t.strip() for t in page.locator('[data-test="inventory-item-name"]').all_inner_texts()]
        prices = [t.strip() for t in page.locator('[data-test="inventory-item-price"]').all_inner_texts()]
        ok = bool(names and prices and names[0] == 'Sauce Labs Onesie' and prices[0] == '$7.99')
        return ('PASS' if ok else 'ONR'), {'path': path, 'first_name': names[0] if names else None, 'first_price': prices[0] if prices else None}
    if case_id == 'SD-08':
        if path != '/checkout-step-two.html':
            return 'NLE', {'path': path}
        ok = page.locator('[data-test="checkout-summary-container"]').is_visible()
        return ('PASS' if ok else 'ONR'), {'path': path}
    if case_id == 'SD-09':
        badge_count = page.locator('[data-test="shopping-cart-badge"]').count()
        header = page.locator('[data-test="complete-header"]')
        header_text = header.first.inner_text().strip() if header.count() else ''
        ok = path == '/checkout-complete.html' and header_text == 'Thank you for your order!' and badge_count == 0
        failure = 'ONR' if path == '/checkout-complete.html' else 'NLE'
        return ('PASS' if ok else failure), {'path': path, 'header': header_text, 'badge_count': badge_count}
    if case_id == 'SD-10':
        ok = path == '/inventory.html' and page.locator('[data-test="inventory-list"]').is_visible()
        return ('PASS' if ok else 'NLE'), {'path': path}
    if case_id == 'SD-11':
        err = page.locator('[data-test="error"]')
        err_text = err.first.inner_text().strip() if err.count() else ''
        ok = path == '/checkout-step-one.html' and 'Postal Code is required' in err_text
        return ('PASS' if ok else 'ONR'), {'path': path, 'error': err_text}
    return None, {'path': path}


def build_eval_record(row, result, case, events, manual_match):
    """Chuyển bản ghi SauceDemo sang định dạng step9-v1 để tính chỉ số chuẩn."""
    intended = normalize_verdict(row['expected_label'])
    verdict = normalize_verdict(row['verdict'])
    reason = str(row.get('reason', 'unknown'))
    ev_summary = measure_evidence(case, events, result)
    record = {
        'record_version': 'saucedemo-audit-v2',
        'attempt_id': f"{row['stage']}/{row['case_id']}/{row['variant']}/{row['mode']}/{row['repeat']}",
        'cohort': 'saucedemo_holdout',
        'case_id': row['case_id'],
        'variant': row['variant'],
        'stage': row['stage'],
        'mode': row['mode'],
        'repeat': row['repeat'],
        'verdict': verdict,
        'reason': reason,
        'failure_category': failure_category(reason),
        **assess_saucedemo(row, events, manual_match),
        'intended_label': intended,
        'expected_oracle': intended,
        'model': row.get('model'),
        'elapsed_s': row.get('elapsed_s'),
        'dom_tokens_sum': row.get('dom_tokens_sum'),
        'dom_bytes_sum': row.get('dom_bytes_sum'),
        'dom_token_max': row.get('dom_token_max'),
        'observed_total_tokens': row.get('observed_total_tokens'),
        'observed_input_tokens': row.get('observed_input_tokens'),
        'observed_output_tokens': row.get('observed_output_tokens'),
        'calls_missing_usage': row.get('calls_missing_usage'),
        'evidence_coverage': ev_summary['coverage'],
        'missing_evidence_status': ev_summary['missing_evidence_status'],
    }
    return record


def write_holdout_report(out: Path, rows: list[dict], metrics: dict, coverage_summary: dict) -> str:
    """Tạo báo cáo Markdown và HTML cho đợt chạy holdout SauceDemo."""
    md_lines = [
        '# Báo cáo thực nghiệm Holdout độc lập — SauceDemo',
        '',
        f'- Tổng lượt chạy: **{len(rows)}**',
        '',
        '## Tổng hợp chỉ số (saucedemo-audit-v2)',
        '',
        'Recall chỉ xét lỗi có bằng chứng thực thi thao tác chính và hậu kiểm khớp. '
        'Cột Toàn bộ dùng tất cả lượt được giao biến thể lỗi. ExactType tính trên TP.',
        '',
        '| Nhóm | Chế độ | Số lượt | TP | FP | FN_PASS | FN_UNCONCLUDED | TN_PASS | U_clean | Precision | Recall | F1 | FPR_all | FPR_decided | ExactType | Coverage | DOM Tokens | API Usage | Toàn bộ | Lượt đo phủ | Thiếu usage |',
        '|---|---|' + '---:|' * 19,
    ]
    for key, summary in sorted(metrics.items()):
        stage, mode = key.split('/', 1) if '/' in key else (key, '')
        c = summary['counts']
        m = summary['metrics']
        r = summary['resources']
        cov = coverage_summary.get(key, {})
        def pct(ratio):
            """Định dạng tỷ lệ Bước 9; hiển thị N/A nếu không biết mẫu số."""
            val = ratio.get('value') if isinstance(ratio, dict) else ratio
            return f"{val * 100:.1f}%" if isinstance(val, (int, float)) else 'N/A'
        cov_str = f"{cov.get('num', 0)}/{cov.get('den', 0)} ({pct(cov.get('val'))})" if cov.get('den') else 'N/A'
        md_lines.append(
            f"| {stage} | {mode} | {c['attempts']} | {c['TP']} | {c['FP']} | {c['FN_PASS']} | {c['FN_UNCONCLUDED']} | {c['TN_PASS']} | {c['U_clean']} | "
            f"{pct(m['precision'])} | {pct(m['recall_verified_faults'])} | {pct(m['f1_detection'])} | {pct(m['FPR_all_valid_normals'])} | {pct(m['FPR_decided'])} | "
            f"{pct(m['fault_type_accuracy_among_tp'])} | {cov_str} | {r.get('dom_tokens_sum')} | {r.get('observed_total_tokens')} | "
            f"{c['assigned_faults_detected']}/{c['assigned_fault_scenarios']} | {cov['measured']}/{c['attempts']} | {r['calls_missing_usage']} |"
        )
    md_lines.extend([
        '',
        '## Chi tiết từng lượt',
        '',
        '| Nhóm | Ca | Biến thể | Chế độ | Lặp | Kỳ vọng | Verdict | Lý do | Hậu kiểm | DOM Tokens | Usage | Giây |',
        '|---|---|---|---|---:|---|---|---|---|---:|---:|---:|',
    ])
    for r in rows:
        md_lines.append(
            f"| {r['stage']} | {r['case_id']} | {r['variant']} | {r['mode']} | {r['repeat']} | {r['expected_label']} | {r['verdict']} | {r['reason']} | {r['application_observed']} | {r.get('dom_tokens_sum', 'N/A')} | {r.get('observed_total_tokens', 'N/A')} | {r.get('elapsed_s', 'N/A')} |"
        )
    md_text = '\n'.join(md_lines) + '\n'
    (out / 'report.md').write_text(md_text, encoding='utf-8')
    summary_html = ''.join(
        '<tr><td>' + html.escape(key) + '</td>' + ''.join(
            f"<td>{m['numerator']}/{m['denominator']}</td>" if m['denominator'] else '<td>—</td>'
            for m in (group['metrics'][name] for name in (
                'fault_scenario_yield', 'recall_verified_faults', 'FPR_all_valid_normals',
                'FPR_decided', 'conclusion_rate', 'fault_type_accuracy_among_tp'))
        ) + '</tr>' for key, group in sorted(metrics.items())
    )
    cells = ''.join(
        '<tr>' + ''.join(f'<td>{html.escape(str(r.get(k, "")))}</td>' for k in (
            'stage', 'case_id', 'variant', 'mode', 'repeat', 'expected_label', 'verdict', 'reason', 'application_observed', 'dom_tokens_sum', 'observed_total_tokens', 'elapsed_s'
        )) + '</tr>'
        for r in rows
    )
    html_doc = (
        '<!doctype html><meta charset="utf-8"><title>SauceDemo Holdout Report</title>'
        '<style>body{font:15px system-ui;margin:24px}table{border-collapse:collapse}th,td{border:1px solid #ccc;padding:6px 10px}</style>'
        '<h1>SauceDemo Holdout Report</h1><table><tr><th>Nhóm</th><th>Đầu cuối</th><th>Recall xác minh</th>'
        '<th>FPR toàn bộ</th><th>FPR có kết luận</th><th>Có kết luận</th><th>Đúng loại trên TP</th></tr>'
        + summary_html + '</table><h2>Nhật ký gốc</h2><table><tr><th>Stage</th><th>Case</th><th>Variant</th><th>Mode</th><th>Repeat</th>'
        '<th>Expected</th><th>Verdict</th><th>Reason</th><th>Audit</th><th>DOM Tokens</th><th>Usage</th><th>Elapsed (s)</th></tr>'
        + cells + '</table>'
    )
    (out / 'summary.html').write_text(html_doc, encoding='utf-8')
    return html_doc


def main(argv=None):
    """Chạy nhóm xác minh, scripted và LLM theo cấu hình khóa rồi xuất kết quả holdout."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--agent', choices=['scripted', 'llm', 'both'], default='both')
    parser.add_argument('--repetitions', type=int, default=2)
    parser.add_argument('--headless', action='store_true')
    parser.add_argument('--cases', nargs='+', help='Lọc danh sách mã ca, ví dụ SD-01 SD-02.')
    parser.add_argument('--variants', nargs='+', help='Lọc biến thể dạng SD-01:standard.')
    parser.add_argument('--model', default='gemini-3.5-flash-lite')
    parser.add_argument('--dom-token-budget', type=int, default=3000)
    args = parser.parse_args(argv)
    if args.repetitions < 1 or args.dom_token_budget < 1:
        parser.error('limits must be positive')

    fixtures_data = json.loads((HOLDOUT_DIR / 'fixtures.json').read_text(encoding='utf-8'))
    labels_data = json.loads((HOLDOUT_DIR / 'labels.json').read_text(encoding='utf-8'))
    variant_accounts = fixtures_data['variant_accounts']
    secret_values = tuple(list(variant_accounts.values()) + ['secret_sauce'])

    # Xây danh sách kịch bản (case_id, variant_id, expected_label) — expected_label chỉ dùng hậu kiểm!
    scenarios = []
    for entry in labels_data['cases']:
        cid = entry['case_id']
        if args.cases and cid not in args.cases:
            continue
        for var in entry['variants']:
            vid = var['variant_id']
            if args.variants and f'{cid}:{vid}' not in args.variants:
                continue
            scenarios.append((cid, vid, var['expected_label'], var.get('manual_check', {}).get('result') == 'MATCH'))
    if not scenarios:
        parser.error('no matching scenarios')

    key = load_api_key() if args.agent != 'scripted' else None
    if args.agent != 'scripted' and not key:
        raise ValueError('api_key_unavailable')
    secrets = tuple(v for v in (key, *secret_values) if v)

    out = ROOT / 'runs/holdout' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    config = {
        'target_environment': 'holdout_saucedemo',
        'base_url': SAUCEDEMO_ORIGIN,
        'model': args.model,
        'prompt_version': LLMAgent.prompt_version,
        'byte_limit': 100000,
        'dom_token_budget': args.dom_token_budget,
        'max_calls': 8,
        'max_decisions': 15,
        'case_timeout_s': 100,
        'repetitions': args.repetitions,
        'versions': {name: version(name) for name in ('playwright', 'google-genai')},
        'python': platform.python_version(),
        'oracle_evidence': 'step8-proof-v1',
        'files_sha256': {
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for base in ('src', 'contracts', 'datasets/holdout/saucedemo')
            for p in (ROOT / base).rglob('*') if p.suffix in {'.py', '.json'}
        },
        'entry_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'scenarios': [[c, v] for c, v, _, _ in scenarios],
        'order': 'AB/BA alternating, reverse for repeat2',
    }

    from playwright.sync_api import sync_playwright
    client = None
    if key:
        from google import genai
        client = genai.Client(api_key=key, http_options=gemini_http_options())

    rows = []
    eval_records = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=args.headless)
        config['versions']['chromium'] = browser.version
        with zipfile.ZipFile(out / 'source.zip', 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for relative in config['files_sha256']:
                archive.write(ROOT / relative, arcname=relative)
            archive.write(Path(__file__), arcname=Path(__file__).name)
        save(out / 'configuration.json', config)

        stages = [('verification', 'scripted', ('integration',), 1)]
        if args.agent in {'scripted', 'both'}:
            stages.append(('scripted', 'scripted', MODES, 1))
        if client:
            stages.append(('llm', 'llm', MODES, args.repetitions))

        for stage, kind, modes, repeats in stages:
            for repeat in range(repeats):
                for index, (case_id, variant_id, expected_label, manual_match) in enumerate(scenarios):
                    order = modes if (repeat + index) % 2 == 0 else modes[::-1]
                    for mode in order:
                        directory = out / stage / f'{repeat + 1}-{case_id}-{variant_id}-{mode}'
                        logger = RunLogger(directory, secrets=secrets)
                        context = browser.new_context()
                        context.route('**/*', guard_saucedemo)
                        page = context.new_page()
                        result = None
                        truth, details = None, {}
                        started = time.monotonic()
                        case = load_case(HOLDOUT_DIR / 'cases' / f'{case_id.lower()}.json')
                        account = variant_accounts[variant_id]
                        fixture_spec = fixtures_data['fixtures'][case['initial']['fixture_id']]
                        session_secrets = {'username': account, 'password': 'secret_sauce'} if case_id == 'SD-01' else {'_account': account}
                        try:
                            fixture = prepare_saucedemo_fixture(context, page, case, fixture_spec, account)
                            session = BrowserSession(
                                page, case_id, secrets=session_secrets,
                                settle_ms=case['steps'][0]['wait']['settle_ms'],
                                expected_origin=SAUCEDEMO_ORIGIN,
                            )
                            agent = (
                                LLMAgent(client, config['model'], secrets=secrets, max_calls=8, timeout_s=15)
                                if kind == 'llm' else scripted_saucedemo_agent(case_id)
                            )
                            pruner = SnapshotPruner(
                                mode, config['byte_limit'],
                                agent.count_tokens if kind == 'llm' else None,
                                config['dom_token_budget'] if kind == 'llm' else None,
                                secrets,
                            )
                            logger.write({'event': 'configuration', 'fixture': fixture, 'mode': mode, 'stage': stage})
                            result = run_case(case, agent, session, pruner, evaluate_step, {**config, 'logger': logger})
                            save(directory / 'signals.json', dict(session._signals))
                            truth, details = audit_saucedemo_state(page, case_id)
                            save_screenshot(page, directory / 'final.png', {})
                        except Exception as error:
                            if result is None:
                                result = {'case_id': case_id, 'verdict': 'INCONCLUSIVE', 'reason': 'setup_or_audit_error', 'error_type': type(error).__name__}
                                # Giữ kết quả runtime riêng với nhãn và kết quả hậu kiểm.
                                logger.save_result(result)
                            save(directory / 'failure.json', redact({'error': str(error), 'type': type(error).__name__}, secrets))
                        finally:
                            context.close()

                        events = [json.loads(line) for line in logger.events_path.read_text('utf-8').splitlines()] if logger.events_path.exists() else []
                        row = {
                            **result,
                            'case_id': case_id,
                            'variant': variant_id,
                            'stage': stage,
                            'agent': kind,
                            'mode': mode,
                            'repeat': repeat + 1,
                            'expected_label': expected_label,
                            'application_observed': truth,
                            'audit_verified': truth == expected_label,
                            'audit_details': details,
                            'total_with_setup_s': round(time.monotonic() - started, 4),
                            'directory': str(directory.relative_to(out)),
                        }
                        row.update(resource_totals(events))
                        rows.append(row)
                        eval_records.append(build_eval_record(row, result, case, events, manual_match))
                        save(out / 'results.json', redact(rows, secrets))
                        print(json.dumps({k: row.get(k) for k in ('stage', 'case_id', 'variant', 'mode', 'repeat', 'verdict', 'reason', 'expected_label', 'application_observed')}, ensure_ascii=False), flush=True)

        metrics = {}
        coverage_summary = {}
        grouped = {}
        for rec in eval_records:
            grouped.setdefault(f"{rec['stage']}/{rec['mode']}", []).append(rec)
        for key_name, items in grouped.items():
            metrics[key_name] = summarize_records(items)
            num = sum((r['evidence_coverage'].get('numerator') or 0) for r in items if isinstance(r.get('evidence_coverage'), dict))
            den = sum((r['evidence_coverage'].get('denominator') or 0) for r in items if isinstance(r.get('evidence_coverage'), dict))
            measured = sum(bool((rec.get('evidence_coverage') or {}).get('denominator')) for rec in items)
            coverage_summary[key_name] = {'num': num, 'den': den, 'val': (num / den) if den else None, 'measured': measured}
            metrics[key_name]['coverage'] = coverage_summary[key_name]
        save(out / 'metrics.json', metrics)
        save(out / 'eval_records.json', eval_records)
        doc = write_holdout_report(out, rows, metrics, coverage_summary)
        print('HOLDOUT_REPORT=' + str(out), flush=True)
        if not args.headless:
            page = browser.new_page()
            page.set_content(doc)
            while browser.is_connected() and not page.is_closed():
                page.wait_for_timeout(1000)
    if client:
        client.close()


if __name__ == '__main__':
    main()
