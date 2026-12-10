"""Đo DOM và chạy A/B có lặp trên AuraMart thử cục bộ hoặc online."""

import argparse
from datetime import datetime, timezone
import hashlib
import html
import json
from pathlib import Path
import sys
import time
import platform
from importlib.metadata import version
from urllib.parse import urlsplit
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))
from run_agent import (CASE_FILES, ensure_user_session, guard_navigation, local_origin, scripted_agent,
                       save_screenshot)
from setup_auramart_session import target_state
from demo.agent_auramart import authenticate_local, prepare_case, install_fault
from demo.auramart_gh02 import SAMSUNG, IPHONE, SAMSUNG_NAME, IPHONE_NAME
from webtest.agent.llm import LLMAgent, AgentError
from webtest.browser.session import BrowserSession
from webtest.pruning.adapter import SnapshotPruner
from webtest.runner.cases import load_case
from webtest.runner.environment import normalize_origin
from webtest.runner.logging import RunLogger
from webtest.runner.loop import run_case
from webtest.runner.measurement import summarize
from webtest.runner.oracle_adapter import evaluate_step
from webtest.runner.security import load_api_key, redact

SCENARIOS = [('DN-01', 'none', 'PASS'), ('GH-02', 'none', 'PASS'), ('TT-03', 'none', 'PASS'),
             ('GH-02', 'L-01', 'ONR'), ('GH-02', 'L-02', 'ONR'), ('TT-03', 'L-07', 'ONR'),
             ('DN-01', 'L-09', 'NLE'), ('TT-03', 'L-11', 'NLE'), ('GH-02', 'CRASH', 'CRASH')]
MODES = ('task_only', 'task_condition')
ONLINE_ORIGIN = 'https://aura-mart-seven.vercel.app'
ONLINE_SCENARIOS = [('GH-02', 'none', 'PASS'), ('GH-02', 'L-01', 'ONR'),
                    ('GH-06', 'none', 'PASS'), ('TK-03', 'none', 'PASS'), ('TT-03', 'none', 'PASS')]
CART_PATH = '/api/cart?locale=vi'


def save(path, value):
    """Lưu JSON có định dạng để nhóm xem và phân tích lại."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def guard_online_cart(route, origin, *, allow_write=True):
    """Cho phép trang đọc dữ liệu và chỉ cho phép ghi vào API giỏ thử."""
    request = route.request
    if request.method not in {'GET', 'HEAD', 'OPTIONS'} and (
        not allow_write or request.method != 'PUT' or request.url != origin + CART_PATH or request.is_navigation_request()
    ):
        route.abort()
        return
    guard_navigation(route, origin)


def show_report(browser, document):
    """Giữ kết quả ở cửa sổ Chromium cho đến khi người dùng đóng."""
    page = browser.new_page()
    page.set_content(document)
    while browser.is_connected() and not page.is_closed():
        page.wait_for_timeout(1000)


def checkout_label(rows, subtotal, shipping, total):
    """Chỉ chấm khi đúng danh tính, số lượng và cấu hình tiền của fixture."""
    expected = {SAMSUNG_NAME: '2', IPHONE_NAME: '1'}
    actual = {name: quantity.split('×')[0].strip() for name, quantity in rows}
    if len(rows) != 2 or actual != expected or subtotal != 57970000 or shipping != 30000:
        return None
    return 'PASS' if total == subtotal + shipping else 'ONR'


def audit_label(page, context, origin, case_id, fault, execution, metadata=None):
    """Đối chiếu trạng thái trực tiếp ngoài DOM lọc, không sửa kết luận Oracle."""
    if fault == 'CRASH':
        return 'CRASH' if (metadata or {}).get('injected') is True else None
    path = urlsplit(page.url).path.rstrip('/')
    if case_id == 'DN-01':
        if context.request.get(origin + '/api/cart?locale=vi').status != 200:
            return None
        return 'PASS' if path == '/vi/account' else 'NLE' if path == '/vi/cart' else None
    if case_id == 'GH-02':
        if path != '/vi/cart':
            return None
        response = context.request.get(origin + '/api/cart?locale=vi')
        if not response.ok:
            return None
        items = {i['sku']: i['quantity'] for i in response.json().get('items', [])}
        return 'PASS' if items == {SAMSUNG: 2, IPHONE: 1} else 'ONR'
    if path == '/vi/cart':
        return 'NLE'
    if path != '/vi/checkout' or not page.locator('.order-items').is_visible():
        return None
    def amount(locator):
        """Đọc tiền từ giao diện để kiểm phép cộng độc lập với Oracle."""
        return int(''.join(c for c in locator.inner_text() if c.isdigit()))
    summary = page.locator('aside.summary')
    lines = page.locator('.order-item')
    observed_rows = [(lines.nth(i).locator('strong').inner_text(), lines.nth(i).locator('span').inner_text())
                     for i in range(lines.count())]
    subtotal = sum(amount(lines.nth(i).locator('div').last) for i in range(lines.count()))
    shipping = amount(summary.locator('.summary-row').nth(1).locator('span').last)
    total = amount(summary.locator('.summary-row.total span').last)
    displayed_subtotal = amount(summary.locator('.summary-row').first.locator('strong'))
    if displayed_subtotal != subtotal:
        return None
    return checkout_label(observed_rows, subtotal, shipping, total)


class RecordedSession:
    """Giữ snapshot đã che cho phép đo bộ lọc trên cùng dữ liệu."""

    def __init__(self, session, secrets):
        """Bọc phiên thật, không lưu handle hoặc dữ liệu xác thực."""
        self.session, self.secrets, self.frames = session, secrets, []

    def observe(self, **kwargs):
        """Lưu dữ liệu công khai trước khi lọc A/B."""
        raw, targets = self.session.observe(**kwargs)
        self.frames.append(redact(raw, self.secrets, preserve_references=True))
        return raw, targets

    def execute(self, *args):
        """Ghi snapshot sau thao tác nếu trình duyệt còn hoạt động."""
        result = self.session.execute(*args)
        if result.get('post_snapshot'):
            self.frames.append(redact(result['post_snapshot'], self.secrets, preserve_references=True))
        return result


def main(argv=None):
    """Xác minh trước, đo bộ lọc, rồi chạy ma trận theo cấu hình đã lưu."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--headless', action='store_true')
    parser.add_argument('--repetitions', type=int, default=2)
    parser.add_argument('--verification-only', action='store_true', help='Chỉ đối chiếu trạng thái trực tiếp, không gọi Gemini.')
    parser.add_argument('--base-url', default='http://127.0.0.1:3338')
    parser.add_argument('--storage-state', type=Path, help='Tệp phiên đăng nhập từ tài khoản thử riêng dùng cho online.')
    online_choices = [f'{case_id}:{variant}' for case_id, variant, _ in ONLINE_SCENARIOS]
    local_choices = [f'{case_id}:{variant}' for case_id, variant, _ in SCENARIOS]
    parser.add_argument('--scenario', choices=list(dict.fromkeys(local_choices + online_choices)),
                        help=f'Chọn một ca/biến thể. Online hỗ trợ {", ".join(online_choices)}.')
    args = parser.parse_args(argv)
    if args.repetitions < 2:
        parser.error('Cần ít nhất hai lần lặp để cân bằng thứ tự A/B.')
    try:
        origin = normalize_origin(args.base_url)
        online = origin.startswith('https://')
        if not online:
            origin = local_origin(origin)
    except ValueError:
        parser.error('URL phải là origin AuraMart hợp lệ.')
    if online and (origin != ONLINE_ORIGIN or not args.storage_state or args.scenario not in online_choices):
        parser.error(f'Online cần origin AuraMart, --storage-state và --scenario trong {", ".join(online_choices)}.')
    scenarios = [s for s in (ONLINE_SCENARIOS if online else SCENARIOS)
                 if args.scenario is None or f'{s[0]}:{s[1]}' == args.scenario]
    if not scenarios:
        parser.error('Kịch bản này yêu cầu chế độ online.')
    runtime = ROOT / '.local/auramart-step6'
    state_secrets = []
    if online:
        login = {}
        try:
            online_state = target_state(json.loads(args.storage_state.read_text('utf-8')), origin)
            state_secrets.extend(cookie['value'] for cookie in online_state['cookies'])
            for entry in online_state['origins']:
                # Bỏ giỏ khách để provider không tự hợp nhất vào giỏ đã reset.
                entry['localStorage'] = [item for item in entry['localStorage']
                                         if item['name'] not in {'auramart.cart.v1', 'auramart.cart.v1.merge'}]
                state_secrets.extend(item['value'] for item in entry['localStorage'])
            if not state_secrets or any(not isinstance(value, str) for value in state_secrets):
                raise ValueError('invalid_session')
        except (OSError, ValueError, AttributeError, KeyError, TypeError):
            parser.error('Tệp phiên thử online thiếu hoặc không hợp lệ. Hãy tạo lại bằng setup_auramart_session.py.')
    else:
        login = json.loads((runtime / 'auramart-research-login.json').read_text('utf-8'))
    key = None if args.verification_only else load_api_key()
    if not args.verification_only and not key:
        raise ValueError('api_key_unavailable')
    secrets = tuple(v for v in (key, login.get('email'), login.get('password'), *state_secrets) if v)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out = ROOT / 'runs/step7' / stamp
    out.mkdir(parents=True)
    from playwright.sync_api import sync_playwright
    client = None
    if key:
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=key, http_options=types.HttpOptions(
            timeout=10000, retry_options=types.HttpRetryOptions(attempts=1)))
    config = {'model': 'gemini-3.5-flash-lite', 'prompt_version': LLMAgent.prompt_version,
              'byte_limit': 100000, 'dom_token_budget': 6000, 'replay_budgets': [1000, 3000, 6000],
              'max_calls': 8, 'max_decisions': 15, 'case_timeout_s': 100,
              'repetitions': args.repetitions, 'order': 'AB then BA, alternating by scenario',
              'label_verifier': 'automated direct-state audit by Codex; no human member sign-off',
              'trace': 'not recorded in step7; screenshots masked',
              'versions': {'python': platform.python_version(), 'playwright': version('playwright')},
              'target_environment': 'online' if online else 'local', 'base_url': origin,
              'scenarios': scenarios, 'verification_only': args.verification_only,
              'files_sha256': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                               for base in ('src', 'contracts', 'datasets/cases', 'demo') for p in (ROOT / base).rglob('*')
                               if p.suffix in {'.py', '.json'}},
              'run_agent_sha256': hashlib.sha256((ROOT / 'run_agent.py').read_bytes()).hexdigest(),
              'entry_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    if client:
        config['versions']['google-genai'] = version('google-genai')
    if online:
        from run_step8 import (AuditController, audit_safely, audit_state, guard_online_case,
                               OnlineSetupError, online_user, prepare_online_checkout)

        session_setup = Path(__file__).with_name('setup_auramart_session.py')
        shared_sources = [Path(__file__).with_name(name) for name in ('run_step8.py', 'report_step7.py')]
        config.update(application_revision=None, revision_source='unknown', app_source_sha256=None,
                      session_setup_sha256=hashlib.sha256(session_setup.read_bytes()).hexdigest(),
                      audit_sources_sha256={path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                                            for path in shared_sources})
        with ZipFile(out / 'source.zip', 'w', compression=ZIP_DEFLATED) as archive:
            for name in config['files_sha256']:
                archive.write(ROOT / name, arcname=Path(name).as_posix())
            archive.write(ROOT / 'run_agent.py', arcname='run_agent.py')
            archive.write(Path(__file__), arcname='run_step7.py')
            archive.write(session_setup, arcname='setup_auramart_session.py')
            for path in shared_sources:
                archive.write(path, arcname=path.name)
    save(out / 'configuration.json', config)
    rows, verification, replay = [], [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=args.headless)
        config['versions']['chromium'] = browser.version
        if not online:
            app = runtime / 'app'
            config['app_source_sha256'] = {str(p.relative_to(app)): hashlib.sha256(p.read_bytes()).hexdigest()
                                          for base in ('src', 'app', 'prisma') for p in (app / base).rglob('*')
                                          if p.suffix in {'.ts', '.tsx', '.prisma', '.sql'}}
        save(out / 'configuration.json', config)

        def execute(case_id, variant, mode, agent, directory, capture=False):
            """Reset ca độc lập và luôn đóng tab khi đã lưu log và ảnh."""
            state = runtime / 'auramart-research-state.json'
            logger = RunLogger(directory, secrets=secrets)
            frames = []
            fault = None
            context = None
            result = None
            session_status = None
            phase = 'authentication'
            online_checkout = online and case_id == 'TT-03'
            try:
                if online:
                    context = browser.new_context(storage_state=online_state, service_workers='block')
                    if online_checkout:
                        context.route('**/*', lambda route: guard_online_case(route, origin, case_id))
                    else:
                        context.route('**/*', lambda route: guard_online_cart(route, origin, allow_write=case_id != 'TK-03'))
                    session_status = context.request.get(origin + CART_PATH, max_redirects=0).status
                    if session_status != 200:
                        raise RuntimeError('online_session_check_failed')
                    if online_checkout and online_user(context, origin).get('emailVerified') is not True:
                        raise OnlineSetupError('online_checkout_verified_account_required')
                else:
                    context = browser.new_context(**({'storage_state': str(state)}
                                if case_id != 'DN-01' and state.exists() else {}))
                    context.route('**/*', lambda route: guard_navigation(route, origin))
                    if case_id != 'DN-01' and ensure_user_session(context, origin, login, authenticate_local):
                        context.storage_state(path=str(state))
                page = context.new_page()
                phase = 'fixture'
                case = load_case(ROOT / 'datasets/cases' / CASE_FILES[case_id])
                fixture = (prepare_online_checkout(context, page, origin, case) if online_checkout
                           else prepare_case(context, page, origin, case_id))
                phase = 'runner'
                fault = install_fault(page, context, origin, variant)
                if online:
                    fault = AuditController(fault, case_id)
                session = RecordedSession(BrowserSession(page, case_id, secrets=login, fault_controller=fault,
                                          settle_ms=case['steps'][0]['wait']['settle_ms'], expected_origin=origin), secrets)
                counter = agent.count_tokens if isinstance(agent, LLMAgent) else None
                pruner = SnapshotPruner(mode=mode, token_budget=config['byte_limit'], counter=counter,
                                        model_token_budget=config['dom_token_budget'] if counter else None, secrets=secrets)
                logger.write({'event': 'configuration', 'fixture': fixture, 'mode': mode, **config})
                result = run_case(case, agent, session, pruner, evaluate_step, {**config, 'logger': logger})
                frames = session.frames
                phase = 'audit'
                metadata = fault.metadata()
                label, details = None, {}
                if capture and online:
                    result, label, details = audit_safely(result, lambda: audit_state(
                        page, context, origin, case_id, variant, result, metadata))
                elif capture:
                    label = audit_label(page, context, origin, case_id, variant, result, metadata)
                if not online or urlsplit(page.url).path.rstrip('/') in {'/vi/cart', '/vi/products'}:
                    save_screenshot(page, directory / 'final.png', login)
                return result, metadata, label, frames, details
            except Exception as error:
                failure = {'case_id': case_id, 'verdict': 'INCONCLUSIVE', 'reason': 'setup_or_audit_error',
                           'error_type': type(error).__name__, 'phase': phase}
                if online:
                    if phase == 'authentication':
                        failure['session_http_status'] = session_status
                    if isinstance(error, OnlineSetupError):
                        failure['setup_reason'] = str(error)
                save(directory / 'failure.json', failure)
                return result or failure, fault.metadata() if fault else {}, None, frames, {}
            finally:
                if context is not None:
                    context.close()

        # Thao tác viết sẵn giúp kiểm tra nhãn trước khi chạy Agent LLM.
        for case_id, variant, expected in scenarios:
            directory = out / 'verification' / f'{case_id}-{variant}'
            result, metadata, observed, frames, details = execute(
                case_id, variant, 'integration', scripted_agent(case_id), directory, True)
            verified = observed == expected and (variant == 'none' or metadata.get('injected') is True)
            item = {'case_id': case_id, 'variant': variant, 'expected': expected, 'observed': observed,
                    'verified': verified, 'fault': metadata, 'result': result}
            if online:
                item['audit_details'] = details
            verification.append(item)
            save(out / 'verification.json', redact(verification, secrets) if online else verification)
            save(directory / 'snapshots.json', frames)
            print(json.dumps({'stage': 'verify', 'case': case_id, 'variant': variant, 'verified': verified,
                              'observed': observed, 'reason': result.get('reason')}, ensure_ascii=False), flush=True)
            # Hai snapshot đầu/cuối của bản chuẩn là tập phát triển đã công bố.
            if variant == 'none' and frames and client and (verified or not online):
                step = load_case(ROOT / 'datasets/cases' / CASE_FILES[case_id])['steps'][0]
                for phase, frame in [('before', frames[0]), ('after', frames[-1])]:
                    for budget in config['replay_budgets']:
                        for mode in MODES:
                            agent = LLMAgent(client, config['model'], secrets=secrets, timeout_s=10)
                            pruner = SnapshotPruner(mode, config['byte_limit'], agent.count_tokens, budget, secrets)
                            row = {'case_id': case_id, 'phase': phase, 'mode': mode, 'budget': budget,
                                   'snapshot_sha256': hashlib.sha256(json.dumps(frame, ensure_ascii=False, sort_keys=True).encode()).hexdigest()}
                            started = time.monotonic()
                            try:
                                obs = pruner.prune(frame, step, remaining_s=20)
                                required = {c['target_object'] for c in step['conditions']}
                                row.update(status='ok', **pruner.last_pruning,
                                           evidence_objects=sorted(obs['evidence']),
                                           evidence_coverage=len(required & obs['evidence'].keys()) / len(required))
                            except AgentError as error:
                                row.update(status=error.code)
                            row.update(elapsed_s=time.monotonic() - started, count_calls=agent.count_calls)
                            replay.append(row)
                            save(out / 'replay.json', replay)

        save(out / 'frozen-configuration.json', config)
        online_failed = online and not all(item['verified'] for item in verification)
        if args.verification_only or online_failed:
            print('VERIFICATION=' + str(out), flush=True)
            if online and not args.headless:
                payload = (out / 'verification.json').read_text('utf-8')
                show_report(browser, '<meta charset="utf-8"><h1>Đối chiếu AuraMart bước 7</h1><pre>'
                            + html.escape(payload) + '</pre>')
            browser.close()
            if client:
                client.close()
            return int(online_failed)
        # Đảo thứ tự A/B theo lượt lặp để giảm ảnh hưởng từ thứ tự thực thi.
        for repeat in range(args.repetitions):
            for index, (case_id, variant, expected) in enumerate(scenarios):
                order = MODES if (repeat + index) % 2 == 0 else MODES[::-1]
                for mode in order:
                    directory = out / 'live' / f'{repeat + 1}-{case_id}-{variant}-{mode}'
                    agent = LLMAgent(client, config['model'], max_calls=8, secrets=secrets, timeout_s=15)
                    result, metadata, _, _, _ = execute(case_id, variant, mode, agent, directory)
                    checked = verification[index]['verified']
                    label = expected if checked and result.get('reason') != 'setup_or_audit_error' and (variant == 'none' or metadata.get('injected')) else None
                    row = {**result, 'case_id': case_id, 'variant': variant, 'mode': mode, 'repeat': repeat + 1,
                           'label': label, 'intended_label': expected, 'fault': metadata,
                           'verification_passed': checked, 'directory': str(directory.relative_to(out))}
                    rows.append(row)
                    save(out / 'results.json', redact(rows, secrets) if online else rows)
                    print(json.dumps({k: row.get(k) for k in ('case_id', 'variant', 'mode', 'repeat', 'verdict', 'reason', 'label')}, ensure_ascii=False), flush=True)
        report = {mode: summarize([r for r in rows if r['mode'] == mode]) for mode in MODES}
        save(out / 'metrics.json', report)
        cells = ''.join('<tr>' + ''.join('<td>' + html.escape(str(r.get(k))) + '</td>' for k in
                        ('case_id', 'variant', 'mode', 'repeat', 'label', 'verdict', 'reason', 'elapsed_s')) + '</tr>' for r in rows)
        revision_note = '<p>Chưa xác minh phiên bản triển khai online.</p>' if online else ''
        document = '<meta charset="utf-8"><title>Bước 7</title><h1>Kết quả bước 7</h1><p>Nhãn kiểm tra tự động; chưa có xác nhận độc lập của thành viên.</p>' + revision_note + '<pre>' + html.escape(json.dumps(report, ensure_ascii=False, indent=2)) + '</pre><table border="1"><tr><th>Ca</th><th>Biến thể</th><th>Cách</th><th>Lặp</th><th>Nhãn</th><th>Kết luận</th><th>Lý do</th><th>Giây</th></tr>' + cells + '</table>'
        (out / 'summary.html').write_text(document, encoding='utf-8')
        print('REPORT=' + str(out), flush=True)
        if not args.headless:
            show_report(browser, document)
    client.close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
