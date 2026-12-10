"""Cấu hình khóa thử phải giữ bí mật và không làm mất khóa cũ khi thất bại."""
import contextlib
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


@unittest.skipUnless(os.name == 'nt', 'Windows DPAPI required')
class GeminiSetupTests(unittest.TestCase):
    def test_private_setup_can_be_read_by_runner_without_printing_key(self):
        """Xác nhận runner đọc được khóa lưu riêng mà khóa không xuất hiện trên đầu ra."""
        from setup_gemini_key import main
        from src.webtest.runner.security import load_api_key
        with tempfile.TemporaryDirectory() as name, patch.dict(os.environ, {'GEMINI_API_KEY': ''}):
            path = Path(name) / 'local' / 'key.dpapi'
            output = io.StringIO()
            with patch('setup_gemini_key.KEY_FILE', path), patch('setup_gemini_key.getpass.getpass', return_value='fixture-secret-9876'), contextlib.redirect_stdout(output):
                self.assertEqual(main(), 0)
            self.assertEqual(load_api_key(path), 'fixture-secret-9876')
            self.assertNotIn('fixture-secret-9876', path.read_text(encoding='ascii'))
            self.assertNotIn('fixture-secret-9876', output.getvalue())

    def test_empty_input_does_not_replace_existing_key(self):
        """Xác nhận đầu vào rỗng bị từ chối và khóa đang lưu được bảo toàn."""
        from setup_gemini_key import main
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / 'key.dpapi'
            path.write_text('existing-encrypted-content', encoding='ascii')
            with patch('setup_gemini_key.KEY_FILE', path), patch('setup_gemini_key.getpass.getpass', return_value='  '), contextlib.redirect_stdout(io.StringIO()):
                self.assertNotEqual(main(), 0)
            self.assertEqual(path.read_text(encoding='ascii'), 'existing-encrypted-content')
