"""Chạy Agent bước 6 trên AuraMart thử riêng; mặc định giữ trình duyệt mở."""

import argparse
from datetime import datetime, timezone
import html
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))
from webtest.agent.scripted import ScriptedAgent
from webtest.runner.cases import load_case
from webtest.runner.logging import RunLogger
from webtest.runner.loop import run_case
from webtest.runner.oracle_adapter import evaluate_step
from webtest.runner.security import load_api_key, redact
from webtest.runner.environment import origin_key, normalize_origin
from webtest.pruning.adapter import SnapshotPruner

CASE_FILES = {'DN-01': 'dn-01-auramart.json', 'GH-02': 'gh-02-auramart.json',
              'TT-03': 'tt-03-auramart.json', 'GH-06': 'gh-06-auramart.json', 'TK-03': 'tk-03-auramart.json'}


def local_origin(value: str) -> str:
    """Từ chối URL ngoài máy local trước mọi reset hoặc thao tác dữ liệu."""
    url = urlsplit(value)
    if (url.scheme != 'http' or url.hostname not in {'127.0.0.1', 'localhost'}
            or url.username or url.password or url.path not in {'', '/'} or url.query or url.fragment):
        raise ValueError('local_origin_required')
    return value.rstrip('/')


def target_options(args):
    """Online yêu cầu ca chỉ định rõ và phiên thử cho các ca cần đăng nhập trước."""
    origin = normalize_origin(args.base_url)
    online = origin.startswith('https://')
    if online and (origin != 'https://aura-mart-seven.vercel.app'
                   or not args.cases or any(case not in CASE_FILES for case in args.cases)
                   or args.variant != 'none' or (set(args.cases) != {'DN-01'} and not args.storage_state)):
        raise ValueError('online_requires_session_and_supported_cases')
    return (origin if online else local_origin(origin)), online


def ensure_user_session(context, origin, login, authenticate):
    """Chỉ tạo phiên mới khi phiên thử không còn được API giỏ chấp nhận."""
    origin = local_origin(origin)
    status = context.request.get(origin + '/api/cart?locale=vi').status
    if status == 401:
        authenticate(context, origin, login)
        return True
    if status != 200:
        raise RuntimeError(f'local_session_check_http_{status}')
    return False


def pilot_metadata(variant, metadata):
    """Đánh dấu bản lỗi hợp lệ chỉ khi hook xác nhận đã tiêm."""
    injected = metadata.get('injected') is True
    return {'fault_injected': injected, 'pilot_valid': variant == 'none' or injected}


def create_llm_agent(client, model, max_calls, secrets, *, agent_type=None):
    """Tạo bộ đếm gọi mô hình riêng cho một ca, tái sử dụng client."""
    if agent_type is None:
        from webtest.agent.llm import LLMAgent
        agent_type = LLMAgent
    return agent_type(client, model, max_calls=max_calls, secrets=secrets)


def guard_navigation(route, origin):
    """Chặn điều hướng rời origin AuraMart được cấu hình, kể cả redirect."""
    request = route.request
    if request.is_navigation_request():
        try:
            same_origin = origin_key(request.url) == origin_key(origin)
        except ValueError:
            same_origin = False
        if not same_origin:
            route.abort()
            return
    route.continue_()


def choose_action(role, name, operation='click', value=None, *, href_suffix=None, scope=None):
    """Tạo lựa chọn mô phỏng theo thông tin hiện có, không lưu ID cũ."""
    def choose(observation, context):
        """Tìm đúng một đích phù hợp và tạo lệnh theo snapshot hiện tại."""
        nodes = [n for n in observation['nodes'] if n['role'] == role and name.lower() in n.get('name', '').lower()
                 and operation in n['actions'] and (href_suffix is None or n.get('href', '').endswith(href_suffix))
                 and (scope is None or n.get('scope') == scope)]
        if len(nodes) != 1:
            return {'kind': 'blocked', 'reason': 'script_target_not_unique'}
        action = {'schema_version': '0.1', 'observation_id': observation['observation_id'],
                  'target_id': nodes[0]['target_id'], 'action': operation}
        if value is not None:
            action['value'] = value
        return {'kind': 'act', 'action': action}
    return choose


def scripted_agent(case_id: str) -> ScriptedAgent:
    """Tạo mốc kiểm tra có kịch bản, không dùng làm kết quả của LLM."""
    if case_id == 'DN-01':
        decisions = [choose_action('textbox', 'email', 'fill', '{{secret:email}}'),
                     choose_action('textbox', 'mật khẩu', 'fill', '{{secret:password}}'),
                     choose_action('button', 'Đăng nhập')]
    elif case_id == 'GH-02':
        decisions = [choose_action('link', 'Samsung Galaxy S24 Ultra', href_suffix='/demo-galaxy-s24-ultra'),
                     choose_action('button', 'Thêm vào giỏ'),
                     choose_action('link', 'Giỏ hàng', href_suffix='/vi/cart', scope='Tài khoản')]
    elif case_id == 'GH-06':
        decisions = [choose_action('button', 'Xóa', scope='Điện thoại Samsung Galaxy S24 Ultra')]
    elif case_id == 'TK-03':
        decisions = [choose_action('combobox', 'Danh mục', 'select', 'mobile'), choose_action('button', 'Áp dụng')]
    else:
        decisions = [choose_action('button', 'Kiểm tra đơn hàng')]
    return ScriptedAgent(decisions)


def argument_parser() -> argparse.ArgumentParser:
    """Khai báo cấu hình pilot có giới hạn, không nhận khóa trên dòng lệnh."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='http://127.0.0.1:3338')
    parser.add_argument('--storage-state', type=Path, help='Phiên đăng nhập thử riêng cho online.')
    parser.add_argument('--cases', nargs='+', choices=[*CASE_FILES, 'all'], default=['all'])
    parser.add_argument('--agent', choices=['scripted', 'llm'], default='scripted')
    parser.add_argument('--model', default='gemini-3.5-flash-lite')
    parser.add_argument('--mode', choices=['integration', 'task_only', 'task_condition'], default='integration')
    parser.add_argument('--variant', choices=['none', 'L-01', 'L-02', 'L-07', 'L-09', 'L-11', 'CRASH'], default='none')
    parser.add_argument('--runtime-dir', type=Path, default=Path(os.environ.get('TEMP', '.')) / 'auramart-research-step6')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--max-calls', type=int, default=30, help='Giới hạn generate_content cho mỗi ca; count_tokens ghi riêng.')
    parser.add_argument('--max-decisions', type=int, default=15)
    parser.add_argument('--case-timeout', type=float, default=300)
    parser.add_argument('--dom-budget', type=int, default=6000, help='Giới hạn byte UTF-8 của JSON DOM.')
    parser.add_argument('--dom-token-budget', type=int, help='Giới hạn token Gemini cho DOM; yêu cầu --agent llm.')
    parser.add_argument('--private-trace', action='store_true', help='Mã hóa trace cục bộ; DN bỏ đoạn điền/gửi thông tin đăng nhập.')
    parser.add_argument('--headless', action='store_true', help='Đóng trình duyệt sau pilot tự động; mặc định mở giao diện và giữ lại.')
    return parser


def save_screenshot(page, path: Path, login: dict) -> None:
    """Chụp kết quả và che trường xác thực/giao hàng trước khi lưu."""
    masks = [page.locator('input[type="password"], input[name="password"], input[name="email"], [autocomplete^="shipping"], .review-address, .address-card, a[href^="mailto:"], a[href^="tel:"]')]
    if login.get('email'):
        masks.append(page.get_by_text(re.compile(re.escape(login['email']))))
    try:
        page.screenshot(path=str(path), mask=masks, timeout=5000, full_page=False)
    except Exception:
        # Tab crash không có ảnh; sự kiện crash trong log là bằng chứng chính.
        pass


def result_html(rows: list[dict], *, online=False) -> str:
    """Tạo trang kết quả cục bộ không chứa đầu vào tài khoản hoặc khóa."""
    columns = ('case_id', 'agent', 'variant', 'verdict', 'reason', 'decisions', 'elapsed_s')
    if online:
        columns += ('application_observed',)
    cells = ''.join('<tr>' + ''.join(f'<td>{html.escape(str(row.get(k, "")))}</td>' for k in columns) + '</tr>'
                    for row in rows)
    target = 'online' if online else 'cục bộ'
    audit_header = '<th>Hậu kiểm</th>' if online else ''
    return ('<!doctype html><meta charset="utf-8"><title>Kết quả Agent bước 6</title>'
            '<style>body{font:17px system-ui;margin:36px;background:#f5f7fa;color:#192433}'
            'table{border-collapse:collapse;background:white}th,td{padding:12px;border:1px solid #ccd5df;text-align:left}'
            f'h1{{font-size:28px}}</style><h1>Pilot Agent — AuraMart {target}</h1>'
            '<p>Kết quả kỹ thuật tích hợp; bộ lọc adapter chưa được nghiệm thu thay cho bộ lọc Huy. Nhãn độc lập chưa khóa.</p>'
            '<table><tr><th>Ca</th><th>Agent</th><th>Biến thể</th><th>Kết luận</th><th>Lý do</th><th>Lượt</th><th>Giây</th>'
            + audit_header + '</tr>'
            + cells + '</table>')


def main(argv=None) -> int:
    """Chuẩn bị từng ca độc lập, chạy Agent và giữ các tab để xem tại chỗ."""
    args = argument_parser().parse_args(argv)
    origin, online = target_options(args)
    if args.max_calls < 1 or args.max_decisions < 1 or args.case_timeout <= 0 or args.dom_budget < 1:
        raise ValueError('positive_limits_required')
    if args.dom_token_budget is not None and (args.dom_token_budget < 1 or args.agent != 'llm'):
        raise ValueError('model_counter_required')
    cases = list(CASE_FILES) if 'all' in args.cases else args.cases
    compatible = {'L-01': 'GH-02', 'L-02': 'GH-02', 'CRASH': 'GH-02',
                  'L-09': 'DN-01', 'L-07': 'TT-03', 'L-11': 'TT-03'}
    if args.variant != 'none' and cases != [compatible[args.variant]]:
        raise ValueError('variant_requires_matching_single_case')
    if online:
        from run_step8 import (AuditController, CART_PATH, OnlineSetupError, audit_safely, audit_state,
                               guard_online_case, online_login, online_user, prepare_online_checkout)

        login = online_login('DN-01:none') if 'DN-01' in cases else {}
        state_file = args.storage_state
        if any(case != 'DN-01' for case in cases) and not state_file.is_file():
            raise ValueError('online_session_not_found')
    else:
        login = json.loads((args.runtime_dir / 'auramart-research-login.json').read_text('utf-8'))
        state_file = args.runtime_dir / 'auramart-research-state.json'
    key = load_api_key() if args.agent == 'llm' else None
    known_secrets = tuple(v for v in (key, login.get('email'), login.get('password')) if v)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output = args.output or ROOT / 'runs' / 'agent' / stamp
    output.mkdir(parents=True, exist_ok=False)
    client = None
    if args.agent == 'llm':
        if not key:
            raise ValueError('api_key_unavailable')
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=key, http_options=types.HttpOptions(
            timeout=60000, retry_options=types.HttpRetryOptions(attempts=1)))
    from playwright.sync_api import sync_playwright
    from webtest.browser.session import BrowserSession
    from demo.agent_auramart import authenticate_local, prepare_case, install_fault
    from demo.step8_auramart import install_fault as install_step8_fault
    rows = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=args.headless)
        for case_id in cases:
            agent = create_llm_agent(client, args.model, args.max_calls, known_secrets) if client is not None else None
            logger = RunLogger(output / case_id, secrets=known_secrets)
            case = load_case(ROOT / 'datasets' / 'cases' / CASE_FILES[case_id])
            case_login = login if not online or case_id == 'DN-01' else {}
            guarded = online and case_id in {'DN-01', 'TT-03'}
            context_options = {} if case_id == 'DN-01' else {'storage_state': str(state_file)}
            if guarded:
                context_options['service_workers'] = 'block'
            context = browser.new_context(**context_options)
            if guarded:
                context.route('**/*', lambda route: guard_online_case(route, origin, case_id))
            else:
                context.route('**/*', lambda route: guard_navigation(route, origin))
            page = context.new_page()
            fault_metadata = {'fault': args.variant, 'injected': False}
            audit = {}
            private_trace = None
            trace_status = 'not_requested' if not args.private_trace else 'not_started'
            try:
                if online:
                    if case_id == 'TT-03' and online_user(context, origin).get('emailVerified') is not True:
                        raise OnlineSetupError('online_checkout_verified_account_required')
                    status = context.request.get(origin + CART_PATH, max_redirects=0, timeout=15000).status
                    if status != (401 if case_id == 'DN-01' else 200):
                        raise OnlineSetupError(f'online_session_check_http_{status}')
                elif case_id != 'DN-01' and ensure_user_session(context, origin, case_login, authenticate_local):
                    context.storage_state(path=str(state_file))
                fixture = (prepare_online_checkout(context, page, origin, case) if guarded and case_id == 'TT-03'
                           else prepare_case(context, page, origin, case_id))
                fault = (install_step8_fault(page, context, origin, case_id, 'none') if online
                         else install_fault(page, context, origin, args.variant))
                if guarded:
                    fault = AuditController(fault, case_id)
                if args.private_trace:
                    from webtest.runner.private_trace import LoginTrace, PrivateTrace
                    trace_type = LoginTrace if case_id == 'DN-01' else PrivateTrace
                    private_trace = trace_type(context, ROOT / '.local' / 'private-traces', stamp + '-' + case_id)
                    private_trace.start()
                    trace_status = 'started'
                session = BrowserSession(page, case_id, secrets=case_login, fault_controller=fault,
                                         settle_ms=case['steps'][0]['wait']['settle_ms'], expected_origin=origin,
                                         login_trace=private_trace if case_id == 'DN-01' else None)
                selected_agent = agent or scripted_agent(case_id)
                pruner = SnapshotPruner(args.mode, args.dom_budget, counter=agent.count_tokens if agent else None,
                                        model_token_budget=args.dom_token_budget, secrets=known_secrets)
                logger.write({'event': 'configuration', 'fixture': fixture, 'agent': args.agent,
                              'target_environment': 'online' if online else 'local', 'base_url': origin,
                              'application_revision': None, 'revision_source': 'unknown' if online else 'local',
                              'model': args.model if agent else None, 'prompt_version': getattr(agent, 'prompt_version', None),
                              'dom_budget': args.dom_budget, 'dom_budget_unit': 'utf8_bytes',
                              'dom_token_budget': args.dom_token_budget, 'mode': args.mode, 'max_decisions': args.max_decisions,
                              'max_calls': args.max_calls, 'case_timeout_s': args.case_timeout,
                              'sdk_retry_attempts': 1, 'fault': fault.metadata()})
                result = run_case(case, selected_agent, session, pruner, evaluate_step,
                                  {'logger': logger, 'max_decisions': args.max_decisions,
                                   'max_calls': args.max_calls, 'case_timeout_s': args.case_timeout})
                fault_metadata = fault.metadata()
                logger.write({'event': 'fault_postcheck', 'metadata': fault_metadata})
                if guarded:
                    _, observed, details = audit_safely(result, lambda: audit_state(
                        page, context, origin, case_id, args.variant, result, fault_metadata,
                        login=case_login if case_id == 'DN-01' else None))
                    audit = {'application_observed': observed, 'audit_verified': observed == 'PASS', 'audit_details': details}
                    logger.write({'event': 'application_postcheck', **audit})
                if not (guarded and case_id == 'DN-01') or audit.get('audit_verified'):
                    save_screenshot(page, output / case_id / 'final.png', case_login)
            except Exception as error:
                reason = str(error) if online and isinstance(error, OnlineSetupError) else 'setup_error'
                result = {'case_id': case_id, 'verdict': 'INCONCLUSIVE', 'reason': reason,
                          'error_type': type(error).__name__, 'decisions': 0}
                if not logger.result_path.exists():
                    logger.save_result(result)
            finally:
                if private_trace is not None and private_trace.started:
                    try:
                        trace_path = private_trace.stop()
                        trace_paths = trace_path if isinstance(trace_path, list) else [trace_path]
                        trace_status = 'encrypted_local_login_gap' if case_id == 'DN-01' else 'encrypted_local'
                        logger.write({'event': 'private_trace', 'status': trace_status,
                                      'paths': [str(path.relative_to(ROOT)) for path in trace_paths]})
                    except Exception:
                        trace_status = 'trace_failed_private_data_may_remain'
                        logger.write({'event': 'private_trace', 'status': trace_status})
            row = {**result, 'agent': args.agent, 'variant': args.variant,
                   'trace_status': trace_status, **pilot_metadata(args.variant, fault_metadata), **audit}
            rows.append(row)
            print(json.dumps({k: row.get(k) for k in ('case_id', 'agent', 'variant', 'verdict', 'reason', 'decisions', 'elapsed_s')}, ensure_ascii=False), flush=True)
            RunLogger(output, secrets=known_secrets).write({'event': 'case_finished', 'result': row})
            # Kết quả và ảnh đã lưu; đóng phiên ca trước khi mở ca tiếp theo.
            context.close()
            if result.get('reason') == 'user_stop':
                break
        (output / 'summary.json').write_text(json.dumps(redact(rows, known_secrets), ensure_ascii=False, indent=2), encoding='utf-8')
        report = result_html(redact(rows, known_secrets), online=online)
        (output / 'summary.html').write_text(report, encoding='utf-8')
        print('REPORT=' + str(output), flush=True)
        if not args.headless:
            summary_page = browser.new_page()
            summary_page.set_content(report)
            summary_page.bring_to_front()
            print('BROWSER_REMAINS_OPEN', flush=True)
            try:
                while browser.is_connected() and not summary_page.is_closed():
                    summary_page.wait_for_timeout(1000)
            except (KeyboardInterrupt, Exception):
                pass
    return 0 if all(row['pilot_valid'] and row['verdict'] in {'PASS', 'ONR', 'NLE', 'CRASH'}
                    and ('application_observed' not in row or row['application_observed'] is not None) for row in rows) else 1


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        reason = str(error) if isinstance(error, ValueError) and str(error) == 'online_login_credentials_required' else type(error).__name__
        print(json.dumps({'status': 'failed', 'reason': reason}), flush=True)
        raise SystemExit(1) from None
