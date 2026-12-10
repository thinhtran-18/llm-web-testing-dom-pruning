"""Kiểm hợp đồng CLI Step 7 với trình duyệt giả lập, không dùng tài khoản thật."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, Mock, patch
from zipfile import ZipFile

import run_step7


class Step7OnlineTests(unittest.TestCase):
    origin = 'https://aura-mart-seven.vercel.app'

    def test_rejects_implicit_or_unsupported_online_scenario_before_setup(self):
        """Từ chối kịch bản online không tường minh hoặc không được hỗ trợ trước khi thiết lập phiên."""
        for origin, options in (
            (self.origin, []),
            (self.origin, ['--storage-state', 'private.json']),
            (self.origin, ['--storage-state', 'private.json', '--scenario', 'TT-03:L-07']),
            (self.origin, ['--scenario', 'GH-02:none']),
            ('https://aura-mart-seven.vercel.app.example.com',
             ['--storage-state', 'private.json', '--scenario', 'GH-02:none']),
        ):
            with self.subTest(origin=origin, options=options), redirect_stderr(io.StringIO()):
                with patch.object(run_step7, 'load_api_key', side_effect=AssertionError):
                    with self.assertRaises(SystemExit) as error:
                        run_step7.main(['--base-url', origin, *options])
                self.assertEqual(error.exception.code, 2)

    def test_online_verification_uses_private_state_without_loading_gemini(self):
        """Xác nhận chế độ xác minh dùng trạng thái riêng và không cần tải cấu hình Gemini."""
        for case_id, status, acted, exit_code in (
            ('GH-02', 200, True, 0), ('GH-02', 401, False, 1),
            ('GH-06', 200, True, 0), ('TK-03', 200, True, 0),
            ('TT-03', 200, True, 0), ('TT-03', 200, False, 1),
        ):
            with self.subTest(case=case_id, status=status, acted=acted), TemporaryDirectory() as temporary:
                root = Path(temporary)
                (root / 'run_agent.py').write_text('# test harness', encoding='utf-8')
                state_file = root / 'personal-session.json'
                cookie = {'domain': 'aura-mart-seven.vercel.app', 'value': 'PRIVATE-SESSION-EXAMPLE'}
                state_file.write_text(json.dumps({'cookies': [cookie, {'domain': 'another.test', 'value': 'discard'}],
                                                  'origins': []}), encoding='utf-8')
                playwright = MagicMock()
                browser = playwright.__enter__.return_value.chromium.launch.return_value
                browser.version = 'test-chromium'
                context = browser.new_context.return_value
                context.request.get.return_value.status = status
                path = {'TK-03': '/vi/products', 'TT-03': '/vi/checkout'}.get(case_id, '/vi/cart')
                page = context.new_page.return_value
                page.url = self.origin + path
                context.request.get.return_value.ok = True
                context.request.get.return_value.json.return_value = {'items': [{'sku': run_step7.IPHONE, 'quantity': 1}]}
                page.locator.return_value.all_inner_texts.return_value = [run_step7.IPHONE_NAME]
                page.locator.return_value.locator.return_value.count.return_value = 1
                page.locator.return_value.locator.return_value.is_visible.return_value = False
                page.locator.return_value.locator.return_value.all_inner_texts.return_value = ['Thiết bị di động']
                controller = Mock()
                controller.metadata.return_value = {'injected': False}
                args = ['--base-url', self.origin + ':443', '--storage-state', str(state_file),
                        '--scenario', f'{case_id}:none', '--verification-only', '--headless']
                wrapped_controller = Mock(wraps=controller)
                wrapped_controller.metadata.return_value = {'injected': False, 'primary_requested': acted}
                with (patch.object(run_step7, 'ROOT', root),
                      patch.object(run_step7, 'load_api_key', side_effect=AssertionError),
                      patch('playwright.sync_api.sync_playwright', return_value=playwright),
                      patch.object(run_step7, 'prepare_case', return_value={}) as prepare,
                      patch.object(run_step7, 'install_fault', return_value=controller),
                      patch.object(run_step7, 'load_case', return_value={'steps': [{'wait': {'settle_ms': 0}}]}),
                      patch.object(run_step7, 'run_case', return_value={'verdict': 'INCONCLUSIVE'}),
                      patch('run_step8.AuditController', return_value=wrapped_controller),
                      patch('run_step8.audit_legacy', return_value='PASS') as legacy_audit,
                      patch('run_step8.prepare_online_checkout', return_value={}) as prepare_checkout,
                      patch('run_step8.online_user', return_value={'emailVerified': True}),
                      redirect_stdout(io.StringIO())):
                    self.assertEqual(run_step7.main(args), exit_code)
                self.assertEqual(context.request.get.call_args_list[0].args, (self.origin + '/api/cart?locale=vi',))
                self.assertEqual(context.request.get.call_args_list[0].kwargs, {'max_redirects': 0})
                browser.new_context.assert_called_once_with(storage_state={'cookies': [cookie], 'origins': []},
                                                            service_workers='block')
                self.assertEqual(prepare.call_count, int(status == 200 and case_id != 'TT-03'))
                self.assertEqual(prepare_checkout.call_count, int(status == 200 and case_id == 'TT-03'))
                self.assertEqual(legacy_audit.call_count, int(acted and case_id in {'TT-03', 'GH-02'}))
                output, = (root / 'runs' / 'step7').iterdir()
                config = json.loads((output / 'configuration.json').read_text('utf-8'))
                self.assertEqual(config['target_environment'], 'online')
                self.assertEqual(config['base_url'], self.origin)
                self.assertIsNone(config['application_revision'])
                self.assertEqual(config['revision_source'], 'unknown')
                self.assertIsNone(config['app_source_sha256'])
                self.assertNotIn('google-genai', config['versions'])
                verification = json.loads((output / 'verification.json').read_text('utf-8'))
                self.assertEqual(len(verification), 1)
                self.assertEqual(verification[0]['verified'], exit_code == 0)
                if status == 401:
                    self.assertEqual(verification[0]['result']['session_http_status'], 401)
                else:
                    self.assertEqual(verification[0]['result']['verdict'], 'INCONCLUSIVE')
                    if not acted:
                        self.assertEqual(verification[0]['audit_details']['reason'], 'primary_action_not_requested')
                if case_id == 'TT-03':
                    handler = context.route.call_args.args[1]
                    route = Mock()
                    route.request.method = 'POST'
                    route.request.url = self.origin + '/api/orders'
                    handler(route)
                    route.abort.assert_called_once_with()
                    route.continue_.assert_not_called()
                with ZipFile(output / 'source.zip') as archive:
                    self.assertEqual(set(archive.namelist()), {'run_agent.py', 'run_step7.py', 'run_step8.py',
                                                               'report_step7.py', 'setup_auramart_session.py'})
                for artifact in output.rglob('*.json*'):
                    self.assertNotIn(cookie['value'], artifact.read_text('utf-8'))
                    self.assertNotIn(state_file.name, artifact.read_text('utf-8'))

    def test_online_browser_route_blocks_non_cart_writes_and_external_navigation(self):
        """Kiểm tra quy tắc route từ chối điều hướng ngoài origin và ghi ngoài API giỏ hàng."""
        for method, destination, navigation, allowed in (
            ('GET', self.origin + '/vi/cart', True, True),
            ('PUT', self.origin + '/api/cart?locale=vi', False, True),
            ('PUT', self.origin + '/api/cart?locale=vi', True, False),
            ('POST', self.origin + '/api/orders', False, False),
            ('POST', self.origin + '/api/cart?locale=vi', False, False),
            ('PUT', 'https://other.test/api/cart?locale=vi', False, False),
            ('GET', 'https://other.test', True, False),
        ):
            with self.subTest(method=method, destination=destination, navigation=navigation):
                route = Mock()
                route.request.method = method
                route.request.url = destination
                route.request.is_navigation_request.return_value = navigation
                run_step7.guard_online_cart(route, self.origin)
                self.assertEqual(route.continue_.call_count, int(allowed))
                self.assertEqual(route.abort.call_count, int(not allowed))
