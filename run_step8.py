"""Chạy đối chiếu Oracle bước 8 trên AuraMart, giữ riêng kết luận và hậu kiểm."""

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import html
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import sys
from tempfile import NamedTemporaryFile
import time
from urllib.parse import unquote, urlsplit
import zipfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))
from run_agent import CASE_FILES, scripted_agent, ensure_user_session, guard_navigation, save_screenshot
from run_step7 import audit_label as audit_legacy, save
from report_step7 import resource_totals
from demo.step8_auramart import prepare, install_fault
from demo.agent_auramart import authenticate_local
from demo.auramart_gh02 import SAMSUNG, IPHONE, SAMSUNG_NAME, IPHONE_NAME
from setup_auramart_session import target_state
from webtest.agent.llm import LLMAgent
from webtest.browser.session import BrowserSession
from webtest.pruning.adapter import SnapshotPruner
from webtest.runner.cases import load_case
from webtest.runner.loop import run_case, is_business_action
from webtest.runner.logging import RunLogger
from webtest.runner.oracle_adapter import evaluate_step
from webtest.runner.security import load_api_key, redact
from webtest.runner.environment import normalize_origin, origin_key

# Tên biến thể và đáp án chỉ dành cho harness; không đưa vào prompt Agent.
SCENARIOS = [('DN-01', 'none', 'PASS'), ('GH-02', 'none', 'PASS'), ('TT-03', 'none', 'PASS'),
             ('GH-06', 'none', 'PASS'), ('TK-03', 'none', 'PASS'),
             ('GH-06', 'DELETE_NO_EFFECT', 'ONR'), ('GH-06', 'FILTERED', 'INCONCLUSIVE'),
             ('GH-06', 'FATAL_SCREEN', 'CRASH'), ('GH-06', 'PAGEERROR_ONLY', 'PASS'),
             ('GH-06', 'CRASH', 'CRASH'), ('TK-03', 'LAST_ROW_WRONG', 'ONR'),
             ('TK-03', 'EMPTY_RESULTS', 'ONR')]
MODES = ('task_only', 'task_condition')
ONLINE_ORIGIN = 'https://aura-mart-seven.vercel.app'
CART_PATH = '/api/cart?locale=vi'


class OnlineSetupError(RuntimeError):
    """Mã lỗi chuẩn bị online có thể lưu vào báo cáo công khai."""


def online_options(args):
    """Chỉ chạy một kịch bản online được hỗ trợ."""
    origin = normalize_origin(args.base_url)
    online = origin.startswith('https://')
    if online and (origin != ONLINE_ORIGIN or args.scenario not in {
        'DN-01:none', 'TT-03:none', 'GH-02:none', 'GH-06:none', 'GH-06:DELETE_NO_EFFECT', 'GH-06:FILTERED',
        'TK-03:none', 'TK-03:LAST_ROW_WRONG', 'TK-03:EMPTY_RESULTS'}):
        raise ValueError('online_requires_session_and_supported_scenario')
    if online and args.scenario != 'DN-01:none' and not args.storage_state:
        raise ValueError('online_requires_session_and_supported_scenario')
    return origin, online


def online_login(scenario):
    """Chỉ lấy credential DN-01 từ môi trường tiến trình."""
    if scenario != 'DN-01:none':
        return {}
    email = os.environ.get('AURAMART_TEST_EMAIL', '').strip()
    password = os.environ.get('AURAMART_TEST_PASSWORD')
    if not email or not password:
        raise ValueError('online_login_credentials_required')
    return {'email': email, 'password': password}


def guard_online_case(route, origin, case_id):
    """Chỉ cho trình duyệt gửi thao tác mạng thuộc phạm vi DN-01 hoặc TT-03."""
    request = route.request
    path = unquote(urlsplit(request.url).path).rstrip('/').lower()
    if request.method not in {'GET', 'HEAD', 'OPTIONS'}:
        allowed_login = (case_id == 'DN-01' and request.method == 'POST' and path == '/api/auth/sign-in/email'
                         and origin_key(request.url) == origin_key(origin))
        if not allowed_login:
            route.abort()
            return
    if case_id == 'TT-03' and (path.removeprefix('/api/').partition('/')[0] in {'orders', 'payments'}
            or (request.is_navigation_request() and path != '/vi/checkout')):
        route.abort()
        return
    guard_navigation(route, origin)


def online_json(context, origin, path, check):
    """Đọc JSON của ứng dụng và chỉ báo mã kiểm tra khi gặp lỗi HTTP."""
    response = context.request.get(origin + path, max_redirects=0, timeout=15000)
    if not response.ok:
        raise OnlineSetupError(f'{check}_http_{response.status}')
    return response.json()


def online_user(context, origin):
    """Đọc tài khoản từ phiên đang nằm trong context."""
    payload = online_json(context, origin, '/api/auth/get-session', 'online_session_check')
    return (payload or {}).get('user') or {}


def check_online_session(context, origin, cart_path, *, expect_unauthenticated=False):
    """Kiểm tra phiên online và tự làm mới access cookie 15 phút khi cần."""
    status = context.request.get(origin + cart_path, max_redirects=0, timeout=15000).status
    if not expect_unauthenticated and status == 401:
        context.request.get(origin + '/api/auth/get-session', max_redirects=0, timeout=15000)
        status = context.request.get(origin + cart_path, max_redirects=0, timeout=15000).status
    expected = 401 if expect_unauthenticated else 200
    if status != expected:
        raise OnlineSetupError(f'online_session_check_http_{status}')
    return status


def prepare_online_checkout(context, page, origin, case):
    """Xác nhận dữ liệu dùng được trước khi fixture thay đổi giỏ thử."""
    from playwright.sync_api import expect

    expected = {condition['condition_id']: condition['expected_value']
                for condition in case['steps'][0]['conditions']}
    config = online_json(context, origin, '/api/config', 'online_checkout_config')
    shipping = config.get('shippingFee')
    if type(shipping) is not int or shipping != int(expected['tt03_shipping']):
        raise OnlineSetupError('online_checkout_shipping_mismatch')
    subtotal = 0
    for sku, slug, name, quantity in (
            (SAMSUNG, 'demo-galaxy-s24-ultra', SAMSUNG_NAME, int(expected['tt03_samsung'])),
            (IPHONE, 'demo-iphone-16', IPHONE_NAME, int(expected['tt03_iphone']))):
        product = online_json(context, origin, f'/api/catalog/{slug}?locale=vi', 'online_checkout_product')
        price, available = product.get('price'), product.get('available')
        if (product.get('sku') != sku or product.get('name') != name or type(price) is not int or price <= 0
                or type(available) is not int or available < quantity):
            raise OnlineSetupError('online_checkout_product_mismatch')
        subtotal += quantity * price
    if subtotal != int(expected['tt03_subtotal']) or subtotal + shipping != int(expected['tt03_total']):
        raise OnlineSetupError('online_checkout_price_mismatch')
    fixture = prepare(context, page, origin, 'TT-03')
    review = page.locator('form').get_by_role('button', name='Kiểm tra đơn hàng', exact=True)
    expect(review).to_be_enabled(timeout=15000)
    return fixture


def audit_online_login(page, context, origin, login, state_path):
    """Xác nhận đúng tài khoản và trang đích rồi mới xuất phiên nếu được yêu cầu."""
    user_email = online_user(context, origin).get('email')
    if not isinstance(user_email, str) or user_email.casefold() != login['email'].casefold():
        return None, {'reason': 'online_login_account_unverified'}
    status = context.request.get(origin + CART_PATH, max_redirects=0, timeout=15000).status
    path = urlsplit(page.url).path.rstrip('/')
    if status != 200 or origin_key(page.url) != origin_key(origin) or path != '/vi/account':
        return None, {'reason': 'online_login_session_or_destination_unverified', 'cart_status': status}
    if (not page.get_by_role('heading', name='Hồ sơ', exact=True).is_visible()
            or not page.get_by_role('button', name='Đăng xuất', exact=True).last.is_visible()):
        return None, {'reason': 'online_login_account_ui_unverified'}
    if state_path is not None:
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state = target_state(context.storage_state(), origin)
        with NamedTemporaryFile(mode='w', dir=state_path.parent, encoding='utf-8', delete=False) as file:
            temporary = Path(file.name)
        try:
            temporary.write_text(json.dumps(state), encoding='utf-8')
            temporary.replace(state_path)
        finally:
            temporary.unlink(missing_ok=True)
    return 'PASS', {'account_verified': True, 'storage_state_saved': state_path is not None}


def gemini_http_options():
    """Dùng v1beta để hỗ trợ model alias như gemini-flash-latest."""
    from google.genai import types
    return types.HttpOptions(api_version='v1beta', timeout=15000,
                             retry_options=types.HttpRetryOptions(attempts=1))


class AuditController:
    """Ghi đã yêu cầu đúng thao tác chính để không gán lỗi cho trạng thái chưa thao tác."""

    def __init__(self, inner, case_id):
        """Giữ controller của đúng ca và đúng tab."""
        self.inner, self.case_id, self.primary_requested = inner, case_id, False

    def after_action(self, page, action, observation, *, deadline=None):
        """Ghi thao tác đã dispatch rồi ủy quyền móc gây lỗi trong cùng hạn."""
        node = next((n for n in observation['nodes'] if n['target_id'] == action.get('target_id')), {})
        if node and is_business_action(self.case_id, action, node, observation):
            self.primary_requested = True
        self.inner.after_action(page, action, observation, deadline=deadline)

    def metadata(self):
        """Trả trạng thái thực tế của móc và thao tác, không gửi cho mô hình."""
        return {**self.inner.metadata(), 'primary_requested': self.primary_requested}


class EvidencePruner(SnapshotPruner):
    """Thử thiếu bằng chứng bằng cách bỏ witness trước khi lọc và đếm."""

    def __init__(self, *args, drop_evidence=False, **kwargs):
        """Chỉ bật biến thể mất bằng chứng khi harness yêu cầu."""
        super().__init__(*args, **kwargs)
        self.drop_evidence = drop_evidence
        self.dropped = False

    def prune(self, snapshot, step, **kwargs):
        """Giữ dữ liệu nguồn nguyên vẹn; mọi thay đổi đều đi qua bộ đếm/hash."""
        if self.drop_evidence:
            snapshot = deepcopy(snapshot)
            before = len(snapshot['nodes'])
            snapshot['nodes'] = [n for n in snapshot['nodes']
                                 if n.get('target_object') != 'cart_item_presence_samsung_s24_ultra']
            self.dropped = self.dropped or len(snapshot['nodes']) != before
        return super().prune(snapshot, step, **kwargs)


def audit_state(page, context, origin, case_id, variant, result, metadata, *, login=None, login_state=None):
    """Đọc trạng thái trực tiếp sau khi đã lưu verdict; không đưa vào Oracle chính."""
    if not metadata.get('primary_requested'):
        return None, {'reason': 'primary_action_not_requested'}
    if variant == 'CRASH':
        return ('CRASH' if metadata.get('injected') else None), {'crash_event': metadata.get('injected')}
    if variant == 'FATAL_SCREEN':
        visible = page.locator('[data-app-fatal=true]').is_visible()
        return ('CRASH' if visible else None), {'fatal_screen': visible}
    if case_id == 'DN-01' and login is not None:
        return audit_online_login(page, context, origin, login, login_state)
    if case_id in {'DN-01', 'GH-02', 'TT-03'}:
        return audit_legacy(page, context, origin, case_id, 'none', result, metadata), {}
    if case_id == 'GH-06':
        response = context.request.get(origin + '/api/cart?locale=vi')
        if not response.ok:
            return None, {'reason': 'audit_cart_api_unavailable'}
        items = {i['sku']: i['quantity'] for i in response.json().get('items', [])}
        names = page.locator('article.cart-row h3').all_inner_texts()
        actual = ('PASS' if items == {IPHONE: 1} and len(names) == 1 and IPHONE_NAME in names[0]
                  else 'ONR' if items == {SAMSUNG: 1, IPHONE: 1} and len(names) == 2 else None)
        return actual, {'cart_items': items, 'visible_rows': names}
    catalog = page.locator('.catalog-products')
    if not catalog.locator('.product-grid').count() or catalog.locator('.loading-state').is_visible():
        return None, {'reason': 'catalog_not_loaded'}
    values = catalog.locator('.product-card .product-meta').all_inner_texts()
    bad = [i for i, text in enumerate(values) if 'Thiết bị di động' not in text]
    return ('PASS' if values and not bad else 'ONR'), {'rows': len(values), 'wrong_category_indices': bad}


def audit_safely(result, audit):
    """Lỗi hậu kiểm chỉ làm mất nhãn đối chiếu, không thay verdict đã lưu."""
    try:
        truth, details = audit()
    except Exception as error:
        truth, details = None, {'audit_error_type': type(error).__name__}
    return result, truth, details


def main():
    """Xác minh Oracle không LLM trước, rồi chạy Gemini A/B có lặp."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--agent', choices=['scripted', 'llm', 'both'], default='both')
    parser.add_argument('--repetitions', type=int, default=2)
    parser.add_argument('--headless', action='store_true')
    parser.add_argument('--scenario', help='Chạy một ca/biến thể, ví dụ GH-06:none.')
    parser.add_argument('--base-url', default='http://127.0.0.1:3338')
    parser.add_argument('--storage-state', help='Tệp phiên đăng nhập thử được lưu riêng.')
    parser.add_argument('--save-login-state', action='store_true', help='Xuất riêng phiên DN-01 online sau hậu kiểm.')
    parser.add_argument('--application-revision', help='Phiên bản ứng dụng do người chạy khai báo.')
    parser.add_argument('--model', default='gemini-3.5-flash-lite', help='Tên model Gemini dùng cho lượt LLM.')
    parser.add_argument('--dom-token-budget', type=int, default=6000, help='Trần token Gemini cho DOM mỗi snapshot.')
    args = parser.parse_args()
    if args.repetitions < 1:
        parser.error('repetitions must be positive')
    if args.dom_token_budget < 1:
        parser.error('dom_token_budget must be positive')
    scenarios = [s for s in SCENARIOS if args.scenario is None or f'{s[0]}:{s[1]}' == args.scenario]
    if not scenarios:
        parser.error('unknown scenario')
    runtime = ROOT / '.local/auramart-step6'
    origin, online = online_options(args)
    online_dn = online and args.scenario == 'DN-01:none'
    if args.save_login_state and not online_dn:
        parser.error('--save-login-state requires online DN-01:none')
    login_state = ROOT / '.local/auramart-online/dn-01-storage-state.json' if args.save_login_state else None
    login = online_login(args.scenario) if online else json.loads((runtime / 'auramart-research-login.json').read_text('utf-8'))
    state_file = runtime / 'auramart-research-state.json'
    if online:
        state_file = None if online_dn else Path(args.storage_state)
        if state_file is not None and not state_file.is_file():
            raise ValueError('online_session_not_found')
    key = load_api_key() if args.agent != 'scripted' else None
    if args.agent != 'scripted' and not key:
        raise ValueError('api_key_unavailable')
    secrets = tuple(v for v in (key, login.get('email'), login.get('password')) if v)
    out = ROOT / 'runs/step8' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True)
    config = {'model': args.model, 'prompt_version': LLMAgent.prompt_version,
              'byte_limit': 100000, 'dom_token_budget': args.dom_token_budget, 'max_calls': 8, 'max_decisions': 15,
              'case_timeout_s': 100, 'repetitions': args.repetitions,
              'versions': {name: version(name) for name in ('playwright', 'google-genai')},
              'python': platform.python_version(), 'oracle_evidence': 'step8-proof-v1',
              'files_sha256': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                               for base in ('src', 'contracts', 'datasets/cases', 'demo')
                               for p in (ROOT / base).rglob('*') if p.suffix in {'.py', '.json'}},
              'entry_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'entrypoints_sha256': {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                                    for name in ('run_step8.py', 'report_step8.py', 'run_agent.py', 'run_step7.py',
                                                 'report_step7.py', 'test_oracle.py', 'setup_auramart_session.py')},
              'legacy_oracle_sha256': hashlib.sha256((ROOT / 'test_oracle.py').read_bytes()).hexdigest(),
              'scenarios': scenarios, 'order': 'AB/BA alternating, reverse for repeat2',
              'trace': 'not recorded; screenshots masked'}
    app = runtime / 'app'
    config['target_environment'] = 'online' if online else 'local'
    config['base_url'] = origin
    config['application_revision'] = args.application_revision
    config['revision_source'] = 'user_declared' if args.application_revision else 'unknown'
    config['app_source_sha256'] = None if online else {str(p.relative_to(app)): hashlib.sha256(p.read_bytes()).hexdigest()
                                  for p in (app / 'src').rglob('*') if p.suffix in {'.ts', '.tsx'}}
    from playwright.sync_api import sync_playwright
    client = None
    if key:
        from google import genai
        client = genai.Client(api_key=key, http_options=gemini_http_options())
    rows = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=args.headless)
        config['versions']['chromium'] = browser.version
        # Lưu nguồn đúng thời điểm chạy để vẫn tái lập được khi tệp làm việc đổi sau này.
        with zipfile.ZipFile(out / 'source.zip', 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for relative in list(config['files_sha256']) + list(config['entrypoints_sha256']):
                archive.write(ROOT / relative, arcname=relative)
        save(out / 'configuration.json', config)
        # Xác minh fixture là nhóm riêng, luôn chạy kể cả khi chỉ chọn Agent LLM.
        stages = [('verification', 'scripted', ('integration',), 1)]
        if args.agent in {'scripted', 'both'}:
            stages.append(('scripted', 'scripted', MODES, 1))
        if client:
            stages.append(('llm', 'llm', MODES, args.repetitions))
        for stage, kind, modes, repeats in stages:
            for repeat in range(repeats):
                for index, (case_id, variant, expected) in enumerate(scenarios):
                    order = modes if (repeat + index) % 2 == 0 else modes[::-1]
                    for mode in order:
                        directory = out / stage / f'{repeat + 1}-{case_id}-{variant}-{mode}'
                        logger = RunLogger(directory, secrets=secrets)
                        state = state_file
                        options = {}
                        if case_id != 'DN-01' and state is not None and state.exists():
                            options['storage_state'] = str(state)
                        guarded = online and case_id in {'DN-01', 'TT-03'}
                        if guarded:
                            options['service_workers'] = 'block'
                        context = browser.new_context(**options)
                        if guarded:
                            context.route('**/*', lambda route: guard_online_case(route, origin, case_id))
                        else:
                            context.route('**/*', lambda route: guard_navigation(route, origin))
                        page = context.new_page()
                        metadata, truth, details = {}, None, {}
                        result = None
                        started = time.monotonic()
                        phase = 'authentication'
                        try:
                            if online:
                                if case_id == 'TT-03' and online_user(context, origin).get('emailVerified') is not True:
                                    raise OnlineSetupError('online_checkout_verified_account_required')
                                check_online_session(context, origin, CART_PATH, expect_unauthenticated=online_dn)
                            elif case_id != 'DN-01' and ensure_user_session(context, origin, login, authenticate_local):
                                context.storage_state(path=str(state))
                            phase = 'case_and_fault'
                            case = load_case(ROOT / 'datasets/cases' / CASE_FILES[case_id])
                            phase = 'fixture'
                            fixture = (prepare_online_checkout(context, page, origin, case)
                                       if online and case_id == 'TT-03' else prepare(context, page, origin, case_id))
                            phase = 'case_and_fault'
                            controller = AuditController(install_fault(page, context, origin, case_id,
                                                         'none' if variant == 'FILTERED' else variant), case_id)
                            session = BrowserSession(page, case_id, secrets=login, fault_controller=controller,
                                      settle_ms=case['steps'][0]['wait']['settle_ms'], expected_origin=origin)
                            agent = (LLMAgent(client, config['model'], secrets=secrets, max_calls=8, timeout_s=15)
                                     if kind == 'llm' else scripted_agent(case_id))
                            pruner = EvidencePruner(mode, config['byte_limit'],
                                      agent.count_tokens if kind == 'llm' else None,
                                      config['dom_token_budget'] if kind == 'llm' else None, secrets,
                                      drop_evidence=variant == 'FILTERED')
                            logger.write({'event': 'configuration', 'fixture': fixture, 'mode': mode,
                                          'stage': stage, 'configuration': 'configuration.json'})
                            phase = 'runner'
                            result = run_case(case, agent, session, pruner, evaluate_step, {**config, 'logger': logger})
                            phase = 'audit'
                            metadata = controller.metadata()
                            if variant == 'FILTERED':
                                metadata['injected'] = pruner.dropped
                            save(directory / 'signals.json', dict(session._signals))
                            result, truth, details = audit_safely(result, lambda: audit_state(
                                page, context, origin, case_id, variant, result, metadata,
                                login=login if online_dn else None, login_state=login_state))
                            if not online_dn or truth == 'PASS':
                                save_screenshot(page, directory / 'final.png', login)
                        except Exception as error:
                            if result is not None:
                                truth, details = None, {'audit_error_type': type(error).__name__}
                            else:
                                reason = str(error) if isinstance(error, OnlineSetupError) else 'setup_or_audit_error'
                                result = {'case_id': case_id, 'verdict': 'INCONCLUSIVE', 'reason': reason,
                                          'error_type': type(error).__name__, 'phase': phase}
                            debug_path = ROOT / '.local/step8-debug.log'
                            debug_path.parent.mkdir(parents=True, exist_ok=True)
                            with debug_path.open('a', encoding='utf-8') as debug:
                                debug.write(json.dumps(redact({'phase': phase, 'detail': str(error)}, secrets), ensure_ascii=False) + '\n')
                            save(directory / 'failure.json', redact(result, secrets))
                        finally:
                            context.close()
                        application_expected = 'PASS' if variant == 'FILTERED' else expected
                        verified = truth == application_expected and (variant == 'none' or metadata.get('injected') is True)
                        row = {**result, 'case_id': case_id, 'variant': variant, 'stage': stage,
                               'agent': kind, 'mode': mode, 'repeat': repeat + 1,
                               'expected_oracle': expected, 'expected_application': application_expected,
                               'application_observed': truth, 'audit_verified': verified, 'fault': metadata,
                               'matches_expected': verified and result['verdict'] == expected,
                               'audit_details': details, 'total_with_setup_s': time.monotonic() - started,
                               'directory': str(directory.relative_to(out))}
                        events = [json.loads(line) for line in logger.events_path.read_text('utf-8').splitlines()] if logger.events_path.exists() else []
                        row.update(resource_totals(events))
                        rows.append(row)
                        save(out / 'results.json', redact(rows, secrets))
                        print(json.dumps({k: row.get(k) for k in ('stage', 'case_id', 'variant', 'mode', 'repeat',
                                                                  'verdict', 'reason', 'audit_verified')}, ensure_ascii=False), flush=True)
        from report_step8 import write_report
        document = write_report(out)
        print('REPORT=' + str(out), flush=True)
        if not args.headless:
            page = browser.new_page()
            page.set_content(document)
            while browser.is_connected() and not page.is_closed():
                page.wait_for_timeout(1000)
    if client:
        client.close()


if __name__ == '__main__':
    main()
