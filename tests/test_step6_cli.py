"""Kiểm tra cổng chạy không tự thực thi khi nhập và chính sách local."""

import importlib.util
from pathlib import Path
import sys
import unittest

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
        from unittest.mock import Mock
        page = Mock()
        self.module.save_screenshot(page, Path('unused.png'), {})
        self.assertIn('input[name="password"]', page.locator.call_args.args[0])
        self.assertIn('a[href^="mailto:"]', page.locator.call_args.args[0])

    def test_online_requires_session_and_explicit_supported_case(self):
        parser = self.module.argument_parser()
        args = parser.parse_args(['--base-url', 'https://aura-mart-seven.vercel.app',
                                  '--storage-state', 'state.json', '--cases', 'GH-06'])
        self.assertEqual(self.module.target_options(args), ('https://aura-mart-seven.vercel.app', True))
        for extra in ([], ['--cases', 'TT-03'], ['--cases', 'GH-06', '--variant', 'CRASH']):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                self.module.target_options(parser.parse_args(['--base-url', 'https://aura-mart-seven.vercel.app',
                                                              '--storage-state', 'state.json', *extra]))

    def test_each_case_gets_independent_model_budget(self):
        """Hai ca dùng cùng client nhưng bộ đếm gọi riêng và cùng giới hạn."""
        class FakeAgent:
            def __init__(self, client, model, *, max_calls, secrets):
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
