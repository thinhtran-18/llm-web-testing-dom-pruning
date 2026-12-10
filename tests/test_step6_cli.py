"""Kiểm tra cổng chạy không tự thực thi khi nhập và chính sách local."""

import importlib.util
from inspect import signature
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]


class CLITests(unittest.TestCase):
    """Không gọi mạng, không đọc khóa trong kiểm thử cấu hình CLI."""

    def setUp(self):
        """Nạp điểm vào để kiểm tra các hàm thuần cấu hình."""
        spec = importlib.util.spec_from_file_location('step6_cli', ROOT / 'run_agent.py')
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)

    def test_local_origin_only(self):
        """Không cho CLI reset fixture trên website từ xa."""
        self.assertEqual(self.module.local_origin('http://127.0.0.1:3338'), 'http://127.0.0.1:3338')
        for unsafe in ('https://example.com', 'http://127.0.0.1:3338@evil.test',
                       'http://127.0.0.1:3338/vi', 'file:///tmp/a'):
            with self.subTest(unsafe=unsafe), self.assertRaises(ValueError):
                self.module.local_origin(unsafe)

    def test_script_targets_current_snapshot(self):
        """Kịch bản không mang ID cũ hoặc mật khẩu thật vào lệnh điền."""
        agent = self.module.scripted_agent('DN-01')
        obs = {'observation_id': 'fresh-1', 'nodes': [
            {'target_id': 'email', 'role': 'textbox', 'name': 'Email', 'actions': ['fill']}]}
        decision = agent.decide(obs, {})
        self.assertEqual(decision['action']['observation_id'], 'fresh-1')
        self.assertEqual(decision['action']['value'], '{{secret:email}}')

    def test_default_config_is_bounded(self):
        """Giới hạn gọi và model mặc định minh bạch trong CLI."""
        args = self.module.argument_parser().parse_args([])
        self.assertEqual(args.model, 'gemini-3.5-flash-lite')
        self.assertEqual(args.max_calls, 30)
        self.assertEqual(args.max_decisions, 15)

    def test_screenshot_masks_password_even_when_made_visible(self):
        """Xác nhận ảnh chụp không tiết lộ mật khẩu ngay cả khi ô nhập đang hiện ký tự."""
        from unittest.mock import Mock
        page = Mock()
        self.module.save_screenshot(page, Path('unused.png'), {})
        self.assertIn('input[name="password"]', page.locator.call_args.args[0])
        self.assertIn('a[href^="mailto:"]', page.locator.call_args.args[0])

    def test_online_requires_session_and_explicit_supported_case(self):
        """Kiểm tra CLI từ chối phiên online thiếu trạng thái hoặc kịch bản được hỗ trợ."""
        parser = self.module.argument_parser()
        origin = 'https://aura-mart-seven.vercel.app'
        for extra in (['--cases', 'GH-06', '--storage-state', 'state.json'], ['--cases', 'DN-01'],
                      ['--cases', 'TT-03', '--storage-state', 'state.json']):
            with self.subTest(extra=extra):
                self.assertEqual(self.module.target_options(parser.parse_args(['--base-url', origin, *extra])),
                                 (origin, True))
        for extra in ([], ['--cases', 'TT-03'], ['--cases', 'DN-01', 'TT-03'],
                      ['--cases', 'GH-06', '--storage-state', 'state.json', '--variant', 'CRASH']):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                self.module.target_options(parser.parse_args(['--base-url', origin, *extra]))

    def test_online_login_requires_password_before_launching_browser(self):
        """Xác nhận CLI kiểm tra mật khẩu trước khi khởi động trình duyệt cho ca đăng nhập."""
        argv = ['--base-url', 'https://aura-mart-seven.vercel.app', '--cases', 'DN-01', '--headless']
        with patch.dict(os.environ, {}, clear=True), patch('playwright.sync_api.sync_playwright') as launch:
            with self.assertRaisesRegex(ValueError, '^online_login_credentials_required$'):
                self.module.main(argv)
            launch.assert_not_called()

    def test_online_agent_reuses_guard_and_audit_for_login_and_review(self):
        """Kiểm tra đăng nhập và xem lại đơn tái sử dụng bước hạn chế thao tác và hậu kiểm."""
        origin = 'https://aura-mart-seven.vercel.app'
        credentials = {'AURAMART_TEST_EMAIL': 'fixture@example.test', 'AURAMART_TEST_PASSWORD': 'fixture-secret'}
        for case_id, status in [('DN-01', 401), ('TT-03', 200)]:
            with self.subTest(case_id=case_id), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                state = root / 'state.json'
                state.write_text('{}', encoding='utf-8')
                output = root / 'report'
                args = ['--base-url', origin, '--cases', case_id, '--storage-state', str(state),
                        '--output', str(output), '--headless']
                with (patch.dict(os.environ, credentials, clear=True),
                      patch('playwright.sync_api.sync_playwright') as playwright,
                      patch('demo.agent_auramart.prepare_case', return_value={}) as prepare,
                      patch('demo.step8_auramart.install_fault') as fault,
                      patch.object(self.module, 'run_case') as run,
                      patch.object(self.module, 'save_screenshot'),
                      patch('webtest.browser.session.BrowserSession') as session,
                      patch('run_step8.guard_online_case') as guard,
                      patch('run_step8.online_user', return_value={'emailVerified': True}) as user,
                      patch('run_step8.prepare_online_checkout', return_value={}) as checkout,
                      patch('run_step8.audit_online_login', return_value=('PASS', {'account_verified': True})) as audit_login,
                      patch('run_step8.audit_legacy', return_value='PASS') as audit_checkout):
                    browser = playwright.return_value.__enter__.return_value.chromium.launch.return_value
                    context = browser.new_context.return_value
                    context.request.get.return_value.status = status
                    fault.return_value.metadata.return_value = {'fault': 'none', 'injected': False}

                    def execute(case, agent, driver, pruner, oracle, config):
                        """Mô phỏng thao tác chính và lưu kết luận giả để chạy tiếp tầng hậu kiểm."""
                        result = {'case_id': case_id, 'verdict': 'PASS', 'reason': 'mock_verdict'}
                        session.call_args.kwargs['fault_controller'].primary_requested = True
                        config['logger'].save_result(result)
                        return result

                    run.side_effect = execute
                    self.assertEqual(self.module.main(args), 0)
                    route = Mock()
                    route_handler = context.route.call_args.args[1]
                    self.assertEqual(len(signature(route_handler).parameters), 1)
                    route_handler(route)
                    guard.assert_called_once_with(route, origin, case_id)
                    if case_id == 'DN-01':
                        browser.new_context.assert_called_once_with(service_workers='block')
                        prepare.assert_called_once()
                        checkout.assert_not_called()
                        audit_login.assert_called_once()
                        self.assertIsNone(audit_login.call_args.args[-1])
                        user.assert_not_called()
                    else:
                        browser.new_context.assert_called_once_with(storage_state=str(state), service_workers='block')
                        user.assert_called_once()
                        checkout.assert_called_once()
                        prepare.assert_not_called()
                        audit_checkout.assert_called_once()
                    summary = (output / 'summary.json').read_text(encoding='utf-8')
                    self.assertEqual(json.loads(summary)[0]['application_observed'], 'PASS')
                    events = [json.loads(line) for line in (output / case_id / 'events.jsonl').read_text(encoding='utf-8').splitlines()]
                    configuration = next(event for event in events if event['event'] == 'configuration')
                    self.assertEqual(configuration['base_url'], origin)
                    self.assertEqual(configuration['target_environment'], 'online')
                    self.assertEqual(configuration['revision_source'], 'unknown')
                    self.assertNotIn(credentials['AURAMART_TEST_PASSWORD'], summary)
                    self.assertEqual(state.read_text(encoding='utf-8'), '{}')

    def test_each_case_gets_independent_model_budget(self):
        """Hai ca dùng cùng client nhưng bộ đếm gọi riêng và cùng giới hạn."""
        class FakeAgent:
            def __init__(self, client, model, *, max_calls, secrets):
                """Ghi mức ngân sách khi từng ca tạo tác nhân giả mới."""
                self.client, self.model, self.max_calls, self.calls = client, model, max_calls, 0
        client = object()
        first = self.module.create_llm_agent(client, 'fixed-model', 3, (), agent_type=FakeAgent)
        first.calls = 3
        second = self.module.create_llm_agent(client, 'fixed-model', 3, (), agent_type=FakeAgent)
        self.assertIs(first.client, second.client)
        self.assertEqual(second.calls, 0)
        self.assertEqual(second.max_calls, 3)

    def test_existing_session_avoids_relogin(self):
        """Phiên dùng được không tiêu thụ giới hạn đăng nhập."""
        from unittest.mock import Mock
        context = Mock()
        context.request.get.return_value.status = 200
        self.module.ensure_user_session(context, 'http://127.0.0.1:3338', {'email':'x','password':'y'}, lambda *a: self.fail('unnecessary login'))
        context.request.get.assert_called_once()

    def test_fault_result_marks_missing_injection_invalid(self):
        """Bản lỗi chưa được tiêm không được báo pilot hợp lệ."""
        result = self.module.pilot_metadata('L-01', {'fault': 'L-01', 'injected': False})
        self.assertFalse(result['pilot_valid'])
        self.assertFalse(result['fault_injected'])
        self.assertTrue(self.module.pilot_metadata('none', {'fault': 'none', 'injected': False})['pilot_valid'])

    def test_guard_rejects_navigation_to_other_origin(self):
        """Redirect cổng khác bị chặn trước khi trình duyệt tải trang."""
        from unittest.mock import Mock
        route = Mock()
        route.request.is_navigation_request.return_value = True
        route.request.url = 'http://127.0.0.1:3339/steal'
        self.module.guard_navigation(route, 'http://127.0.0.1:3338')
        route.abort.assert_called_once()
        route.continue_.assert_not_called()

    def test_cart_link_selects_unique_header_scope(self):
        """Hai liên kết giỏ cùng tên được phân biệt bằng vùng tài khoản."""
        choose = self.module.choose_action('link', 'Giỏ hàng', href_suffix='/vi/cart', scope='Tài khoản')
        obs = {'observation_id': 'fresh', 'nodes': [
            {'target_id': 'header', 'role': 'link', 'name': 'Giỏ hàng', 'scope': 'Tài khoản', 'href': '/vi/cart', 'actions': ['click']},
            {'target_id': 'product', 'role': 'link', 'name': 'Giỏ hàng', 'scope': 'Samsung', 'href': '/vi/cart', 'actions': ['click']}]}
        self.assertEqual(choose(obs, {})['action']['target_id'], 'header')


if __name__ == '__main__':
    unittest.main()
