"""Kiểm tra cấu hình khóa GĐ 3 (--dom-token-budget và tự làm mới phiên online)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

import run_step8


class Gd3FreezeTests(unittest.TestCase):
    def test_check_online_session_refreshes_expired_access_cookie(self):
        """Kiểm tra trình tự xác minh giỏ, làm mới phiên rồi xác minh lại sau lỗi 401."""
        context = Mock()
        # Mỗi trạng thái là một yêu cầu riêng: giỏ hàng, làm mới phiên, rồi giỏ hàng.
        context.request.get.side_effect = [
            SimpleNamespace(status=401),
            SimpleNamespace(status=200),
            SimpleNamespace(status=200),
        ]
        status = run_step8.check_online_session(context, run_step8.ONLINE_ORIGIN, run_step8.CART_PATH)
        self.assertEqual(status, 200)
        self.assertEqual(
            [call.args[0] for call in context.request.get.call_args_list],
            [
                run_step8.ONLINE_ORIGIN + run_step8.CART_PATH,
                run_step8.ONLINE_ORIGIN + '/api/auth/get-session',
                run_step8.ONLINE_ORIGIN + run_step8.CART_PATH,
            ],
        )

    def test_check_online_session_raises_when_refresh_fails_and_skips_refresh_for_dn01(self):
        """Phân biệt phiên hết hạn sau khi làm mới với trạng thái chưa đăng nhập của DN-01."""
        context = Mock()
        context.request.get.side_effect = [
            SimpleNamespace(status=401),
            SimpleNamespace(status=200),
            SimpleNamespace(status=401),
        ]
        with self.assertRaisesRegex(run_step8.OnlineSetupError, '^online_session_check_http_401$'):
            run_step8.check_online_session(context, run_step8.ONLINE_ORIGIN, run_step8.CART_PATH)

        dn_context = Mock()
        dn_context.request.get.return_value = SimpleNamespace(status=401)
        self.assertEqual(
            run_step8.check_online_session(dn_context, run_step8.ONLINE_ORIGIN, run_step8.CART_PATH, expect_unauthenticated=True),
            401,
        )
        self.assertEqual(dn_context.request.get.call_count, 1)

    def test_run_step8_records_custom_dom_token_budget(self):
        """Đối chiếu trần token truyền từ CLI với cấu hình lưu và bộ lọc được khởi tạo."""
        with tempfile.TemporaryDirectory() as directory:
            temp_root = Path(directory)
            runtime = temp_root / '.local/auramart-step6'
            (runtime / 'app/src').mkdir(parents=True)
            (runtime / 'auramart-research-login.json').write_text(
                json.dumps({'email': 'u@example.test', 'password': 'pw'}), encoding='utf-8'
            )
            (runtime / 'auramart-research-state.json').write_text('{}', encoding='utf-8')
            (temp_root / 'src').mkdir()
            (temp_root / 'contracts').mkdir()
            (temp_root / 'datasets/cases').mkdir(parents=True)
            (temp_root / 'demo').mkdir()
            for name in ('run_step8.py', 'report_step8.py', 'run_agent.py', 'run_step7.py',
                         'report_step7.py', 'test_oracle.py', 'setup_auramart_session.py'):
                (temp_root / name).write_text('# stub\n', encoding='utf-8')
            (temp_root / 'datasets/cases/gh-06-auramart.json').write_text('{}', encoding='utf-8')
            mock_pw = MagicMock()
            browser = mock_pw.return_value.__enter__.return_value.chromium.launch.return_value
            browser.version = '1.0'
            context = browser.new_context.return_value
            context.new_page.return_value = Mock()
            pruner_calls = []

            def make_pruner(*args, **kwargs):
                """Ghi đối số khởi tạo bộ lọc để đối chiếu với tùy chọn CLI."""
                pruner_calls.append((args, kwargs))
                return Mock()

            fake_fault = Mock()
            fake_fault.metadata.return_value = {'fault': 'none', 'injected': False}
            fake_case = {'case_id': 'GH-06', 'steps': [{'step_id': 's', 'wait': {'settle_ms': 10}, 'conditions': []}]}

            with (
                patch.object(run_step8, 'ROOT', temp_root),
                patch.object(run_step8, 'ensure_user_session', return_value=False),
                patch.object(run_step8, 'load_case', return_value=fake_case),
                patch.object(run_step8, 'prepare', return_value={'case_id': 'GH-06'}),
                patch.object(run_step8, 'install_fault', return_value=fake_fault),
                patch.object(run_step8, 'BrowserSession'),
                patch.object(run_step8, 'EvidencePruner', side_effect=make_pruner),
                patch.object(run_step8, 'run_case', return_value={'case_id': 'GH-06', 'verdict': 'PASS', 'reason': 'ok'}),
                patch.object(run_step8, 'audit_safely', return_value=({'case_id': 'GH-06', 'verdict': 'PASS', 'reason': 'ok'}, 'PASS', {})),
                patch.object(run_step8, 'save_screenshot'),
                patch.object(run_step8, 'resource_totals', return_value={}),
                patch('playwright.sync_api.sync_playwright', mock_pw),
                patch('report_step8.write_report', return_value='<html/>'),
                patch.object(sys, 'argv', ['run_step8.py', '--agent', 'scripted', '--scenario', 'GH-06:none', '--dom-token-budget', '3000', '--headless']),
            ):
                run_step8.main()
            run_dirs = list((temp_root / 'runs/step8').iterdir())
            self.assertEqual(len(run_dirs), 1)
            config = json.loads((run_dirs[0] / 'configuration.json').read_text(encoding='utf-8'))
            self.assertEqual(config['dom_token_budget'], 3000)
            self.assertTrue(pruner_calls)


if __name__ == '__main__':
    unittest.main()
