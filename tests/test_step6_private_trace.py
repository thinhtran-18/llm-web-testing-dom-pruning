"""Kiểm tra trace riêng tư với dữ liệu hoàn toàn giả."""

import os
import tempfile
import time
import zipfile
from io import BytesIO
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from src.webtest.runner.private_trace import PrivateTrace, TraceError, protect_bytes, unprotect_bytes


class PrivateTraceTests(unittest.TestCase):
    """Kiểm tra lưu trace mã hóa và xử lý lỗi an toàn."""

    def test_encrypted_trace_verified_and_raw_removed(self):
        """Chỉ xóa ZIP thô sau khi bản mã đã được giải mã đúng."""
        with tempfile.TemporaryDirectory() as temp:
            context = Mock()
            context.tracing.stop.side_effect = lambda path: Path(path).write_bytes(b'fake-trace-password')
            trace = PrivateTrace(context, Path(temp), 'run-1')
            with patch('src.webtest.runner.private_trace.protect_bytes', side_effect=lambda b: b'encrypted:' + b), \
                 patch('src.webtest.runner.private_trace.unprotect_bytes', side_effect=lambda b: b.removeprefix(b'encrypted:')):
                trace.start()
                path = trace.stop()
            context.tracing.start.assert_called_once_with(screenshots=False, snapshots=False, sources=False)
            self.assertTrue(path.is_file())
            self.assertTrue(path.name.endswith('.dpapi'))
            self.assertFalse(list(Path(temp).rglob('*.zip')))

    def test_encryption_failure_keeps_private_raw(self):
        """Giữ trace thô trong thư mục riêng khi mã hóa thất bại."""
        with tempfile.TemporaryDirectory() as temp:
            context = Mock()
            context.tracing.stop.side_effect = lambda path: Path(path).write_bytes(b'fake-trace')
            trace = PrivateTrace(context, Path(temp), 'run-2')
            trace.start()
            with patch('src.webtest.runner.private_trace.protect_bytes', side_effect=RuntimeError('sensitive')):
                with self.assertRaisesRegex(TraceError, '^trace_encryption_failed$'):
                    trace.stop()
            self.assertEqual(len(list(Path(temp).rglob('*.zip'))), 1)

    @unittest.skipUnless(os.name == 'nt', 'Windows DPAPI required')
    def test_windows_dpapi_binary_roundtrip(self):
        """DPAPI giữ nguyên byte nhị phân mà không lưu bản rõ."""
        data = b'\0fake-trace\xff'
        self.assertEqual(unprotect_bytes(protect_bytes(data)), data)

    def test_run_id_cannot_escape_directory(self):
        """Không nhận mã lượt chạy chứa ký tự đường dẫn."""
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                PrivateTrace(Mock(), Path(temp), '../unsafe')

    def test_login_trace_pauses_before_first_action_and_resumes_only_after_verified_login(self):
        """Không ghi bước nhập hay gửi thông tin đăng nhập vào trace."""
        from src.webtest.runner.private_trace import LoginTrace
        with tempfile.TemporaryDirectory() as temp:
            context = Mock()
            context.tracing.stop.side_effect = lambda path: Path(path).write_bytes(b'fake-trace')
            trace = LoginTrace(context, Path(temp), 'run-login')
            with patch('src.webtest.runner.private_trace.protect_bytes', side_effect=lambda b: b'x' + b), \
                 patch('src.webtest.runner.private_trace.unprotect_bytes', side_effect=lambda b: b[1:]):
                trace.start()
                trace.before_action()
                self.assertFalse(trace.active)
                trace.after_action({'status': 'ok', 'stable': True}, {'url': 'http://localhost/vi/sign-in', 'nodes': []})
                self.assertFalse(trace.active)
                trace.after_action({'status': 'ok', 'stable': True}, {'url': 'http://localhost/vi/account', 'nodes': [
                    {'name': 'Hồ sơ'}, {'name': 'Đăng xuất'}]})
                self.assertTrue(trace.active)
                paths = trace.stop()
            self.assertEqual(len(paths), 2)
            self.assertTrue(all(path.is_file() for path in paths))
            self.assertEqual(context.tracing.start.call_count, 2)

    @unittest.skipUnless(os.name == 'nt', 'Windows DPAPI required')
    def test_login_trace_real_browser_excludes_password_and_post_body(self):
        """Kiểm tra trace thật không chứa mật khẩu qua thao tác và request."""
        from playwright.sync_api import sync_playwright
        from src.webtest.browser.session import BrowserSession
        from src.webtest.runner.private_trace import LoginTrace
        secret = 'Only-For-Trace-Regression-7529'
        email = 'dummy-trace-7529@example.test'
        with tempfile.TemporaryDirectory() as temp, sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            context = browser.new_context()
            def handle(route):
                """Trả biểu mẫu và trang tài khoản giả không đi ra mạng."""
                if route.request.url.endswith('/vi/account'):
                    route.fulfill(content_type='text/html; charset=utf-8', body='<h1>Hồ sơ</h1><button>Đăng xuất</button>')
                else:
                    route.fulfill(content_type='text/html; charset=utf-8', body=(
                        '<form method="post" action="/vi/account">'
                        '<input type="email" name="email" aria-label="Email">'
                        '<input type="password" name="password" aria-label="Mật khẩu">'
                        '<button type="submit">Đăng nhập</button></form>'))
            context.route('http://localhost:6323/**', handle)
            page = context.new_page()
            page.goto('http://localhost:6323/vi/sign-in')
            trace = LoginTrace(context, Path(temp), 'real-login')
            trace.start()
            driver = BrowserSession(page, 'DN-01', secrets={'email': email, 'password': secret}, login_trace=trace)
            def act(name, operation, value=None):
                """Thực hiện theo mã đích từ snapshot mới nhất."""
                snapshot, targets = driver.observe(deadline=time.monotonic() + 5)
                node = next(n for n in snapshot['nodes'] if n['name'] == name and operation in n['actions'])
                action = {'schema_version': '0.1', 'observation_id': snapshot['observation_id'],
                          'target_id': node['target_id'], 'action': operation}
                if value is not None:
                    action['value'] = value
                return driver.execute(action, targets, time.monotonic() + 5)
            self.assertEqual(act('Email', 'fill', '{{secret:email}}')['status'], 'ok')
            self.assertEqual(act('Mật khẩu', 'fill', '{{secret:password}}')['status'], 'ok')
            self.assertEqual(act('Đăng nhập', 'click')['status'], 'ok')
            paths = trace.stop()
            self.assertEqual(len(paths), 2)
            for path in paths:
                with zipfile.ZipFile(BytesIO(unprotect_bytes(path.read_bytes()))) as archive:
                    for name in archive.namelist():
                        data = archive.read(name)
                        self.assertNotIn(secret.encode(), data, name)
                        self.assertNotIn(email.encode(), data, name)
            context.close()
            browser.close()
