"""Kiểm tra quy tắc origin dùng cho môi trường online."""
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from webtest.runner.environment import normalize_origin, origin_key


class OnlineEnvironmentTests(unittest.TestCase):
    def test_https_origin_and_default_port(self):
        """Kiểm tra chuẩn hóa origin HTTPS và cổng mặc định trước khi so sánh."""
        self.assertEqual(normalize_origin('https://aura-mart-seven.vercel.app/'),
                         'https://aura-mart-seven.vercel.app')
        self.assertEqual(origin_key('https://aura-mart-seven.vercel.app:443/a'),
                         origin_key('https://aura-mart-seven.vercel.app/b'))

    def test_reject_unsafe_input(self):
        """Kiểm tra các định dạng địa chỉ ngoài chính sách bị từ chối ở bước xác thực."""
        for value in ('http://example.com', 'https://user:pass@example.com',
                      'https://example.com/vi', 'https://example.com/?a=1',
                      'https://example.com:0', 'file:///tmp'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                normalize_origin(value)

    def test_loopback_remains_available(self):
        """Xác nhận loopback vẫn được hỗ trợ cho kiểm thử cục bộ."""
        self.assertEqual(normalize_origin('http://127.0.0.1:3338'), 'http://127.0.0.1:3338')

    def test_fixture_accepts_https_origin(self):
        """Xác nhận fixture nhận origin HTTPS hợp lệ để xác minh đúng máy chủ."""
        from demo.agent_auramart import _local_origin
        self.assertEqual(_local_origin('https://aura-mart-seven.vercel.app'),
                         'https://aura-mart-seven.vercel.app')

    def test_online_runner_requires_explicit_scenario_and_session(self):
        """Xác nhận runner online đòi hỏi kịch bản hỗ trợ và thông tin phiên tường minh."""
        from run_step8 import online_options
        from argparse import Namespace
        for scenario, state in ((None, 'state.json'), ('GH-06:none', None), ('TT-03:none', None),
                                ('DN-01:L-09', None), ('TT-03:L-07', 'state.json')):
            with self.subTest(scenario=scenario), self.assertRaises(ValueError):
                online_options(Namespace(base_url='https://aura-mart-seven.vercel.app', scenario=scenario,
                                         storage_state=state))
        for scenario, state in (('GH-06:none', 'state.json'), ('TT-03:none', 'state.json'), ('DN-01:none', None)):
            with self.subTest(scenario=scenario):
                origin, online = online_options(Namespace(base_url='https://aura-mart-seven.vercel.app',
                                                scenario=scenario, storage_state=state))
                self.assertEqual(origin, 'https://aura-mart-seven.vercel.app')
                self.assertTrue(online)

    def test_gemini_http_options_use_beta_api_for_alias(self):
        """Kiểm tra tùy chọn SDK chọn API beta cho alias mô hình cần hỗ trợ."""
        try:
            import google.genai  # noqa: F401
        except ImportError:
            self.skipTest('google-genai chỉ cần cho chế độ Gemini')
        from run_step8 import gemini_http_options
        self.assertEqual(gemini_http_options().api_version, 'v1beta')

    def test_session_export_excludes_unrelated_cookies_and_storage(self):
        """Xác nhận dữ liệu phiên chỉ giữ cookie và bộ nhớ của origin được yêu cầu."""
        from setup_auramart_session import target_state
        state = {'cookies': [{'domain': 'aura-mart-seven.vercel.app', 'name': 'ok'},
                             {'domain': 'evil.test', 'name': 'other'}],
                 'origins': [{'origin': 'https://evil.test', 'localStorage': []},
                             {'origin': 'https://aura-mart-seven.vercel.app', 'localStorage': []}]}
        result = target_state(state, 'https://aura-mart-seven.vercel.app')
        self.assertEqual([x['name'] for x in result['cookies']], ['ok'])
        self.assertEqual([x['origin'] for x in result['origins']], ['https://aura-mart-seven.vercel.app'])

    def test_chrome_export_saves_only_target_cookies_after_session_check(self):
        """Kiểm tra dữ liệu xuất từ Chrome đã qua xác minh và lọc cookie mục tiêu."""
        import json
        import tempfile
        from setup_auramart_session import chrome_export_script
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'state.json'
            origin = 'https://aura-mart-seven.vercel.app'
            calls = {'status': 401}
            def js(script):
                """Giả lập kết quả JavaScript để kiểm thao tác xuất phiên mà không mở Chrome thật."""
                return calls['status'] if script.startswith('fetch(') else []
            env = {'list_tabs': lambda: [{'url': origin + '/vi', 'targetId': 'tab'}],
                   'switch_tab': lambda _: None, 'activate_tab': lambda _: None,
                   'js': js, 'cdp': lambda *a, **k: {'cookies': [
                       {'name':'session', 'value':'x', 'domain':'aura-mart-seven.vercel.app', 'path':'/'},
                       {'name':'other', 'value':'y', 'domain':'elsewhere.example', 'path':'/'}]}}
            exec(chrome_export_script(origin, path), env)
            self.assertFalse(path.exists())
            calls['status'] = 200
            exec(chrome_export_script(origin, path), env)
            state = json.loads(path.read_text(encoding='utf-8'))
            self.assertEqual([c['name'] for c in state['cookies']], ['session'])

    def test_navigation_matches_default_https_port_and_blocks_other_origin(self):
        """Xác nhận cổng HTTPS tường minh và mặc định tương đương khi kiểm origin."""
        from run_agent import guard_navigation
        route = Mock()
        route.request.is_navigation_request.return_value = True
        route.request.url = 'https://aura-mart-seven.vercel.app:443/vi'
        guard_navigation(route, 'https://aura-mart-seven.vercel.app')
        route.continue_.assert_called_once()
        route.reset_mock()
        route.request.is_navigation_request.return_value = True
        route.request.url = 'https://aura-mart-seven.vercel.app.evil.test/vi'
        guard_navigation(route, 'https://aura-mart-seven.vercel.app')
        route.abort.assert_called_once()


if __name__ == '__main__':
    unittest.main()
