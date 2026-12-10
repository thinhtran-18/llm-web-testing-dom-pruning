"""Kiểm thử che dữ liệu nhạy cảm, nạp khóa API và lưu nhật ký gốc bất biến."""

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


class SecurityTests(unittest.TestCase):
    def test_nested_redaction_masks_fields_and_embedded_secrets(self):
        """Che giá trị, thông tin xác thực và bí mật cả trong dòng log tự do."""
        from src.webtest.runner.security import redact

        data = {
            "Authorization": "unprefixed-auth", "token_count": 21, "Cookie": {"session": "private-cookie"},
            "nested": [{"apiKey": "opaque-api", "password": "opaque-password", "email": "name@domain.example"}],
            "message": "Bearer abc.DEF_90 password=assigned-password pilot@example.test Some secret xyz/12",
            "url": "https://localhost/checkout?api_key=opaque-query&cart=1&secret=xyz%2F12",
            "search_url": "https://localhost/review?q=demo@portal.test",
            "google": "AIza01234567890123456789012345678901234", "xyz/12": "value",
            "action": {"value": "{{secret:password}}"},
        }
        safe = redact(data, ("xyz/12",))
        serialized = json.dumps(safe)
        for secret in (
            "unprefixed-auth", "private-cookie", "opaque-api", "opaque-password", "name@domain.example",
            "abc.DEF_90", "assigned-password", "pilot@example.test", "xyz/12", "xyz%2F12", "opaque-query",
            "AIza01234567890123456789012345678901234",
        ):
            self.assertNotIn(secret, serialized)
        self.assertEqual(safe["token_count"], 21)
        self.assertIn("cart=1", safe["url"])
        self.assertEqual(safe["search_url"], "https://localhost/review?q=[REDACTED]")
        self.assertEqual(safe["action"]["value"], "{{secret:password}}")
        self.assertEqual(redact(safe, ("xyz/12",)), safe)
        self.assertEqual(data["Authorization"], "unprefixed-auth")

    def test_load_api_key_prefers_environment_and_does_not_require_a_key(self):
        """Ưu tiên biến môi trường, trả None khi không có nguồn khóa."""
        from src.webtest.runner.security import load_api_key

        with tempfile.TemporaryDirectory() as directory:
            missing_path = Path(directory) / "missing.dpapi"
            with patch.dict(os.environ, {"GEMINI_API_KEY": "  test-environment-value  "}):
                self.assertEqual(load_api_key(missing_path), "test-environment-value")
            with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
                self.assertIsNone(load_api_key(missing_path))

    def test_invalid_ciphertext_raises_a_safe_error(self):
        """Lỗi tệp khóa hỏng không đưa nội dung tệp vào thông báo."""
        from src.webtest.runner.security import CredentialError, load_api_key

        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            encrypted_path = Path(directory) / "test.dpapi"
            encrypted_path.write_text("not-base64 private-file-contents!", encoding="ascii")
            with self.assertRaisesRegex(CredentialError, "^api_key_unavailable$"):
                load_api_key(encrypted_path)

    def test_events_are_appended_and_original_result_is_immutable(self):
        """Ghi dữ liệu đã che và từ chối thay kết luận gốc."""
        from src.webtest.runner.logging import RunLogger

        with tempfile.TemporaryDirectory() as directory:
            logger = RunLogger(Path(directory) / "run", secrets=("fixture-credential",))
            logger.write({"event": "first", "value": "fixture-credential"})
            logger.write({"event": "second", "headers": {"authorization": "internal-value"}})
            entries = [json.loads(line) for line in logger.events_path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual([entry["event"] for entry in entries], ["first", "second"])
            self.assertNotIn("fixture-credential", json.dumps(entries))
            self.assertNotIn("internal-value", json.dumps(entries))

            logger.save_result({"verdict": "NLE", "email": "pilot@example.com", "message": "fixture-credential"})
            first_result = logger.result_path.read_bytes()
            with self.assertRaises(FileExistsError):
                logger.save_result({"verdict": "PASS"})
            self.assertEqual(logger.result_path.read_bytes(), first_result)
            self.assertEqual(json.loads(first_result)["verdict"], "NLE")
            self.assertNotIn(b"pilot@example.com", first_result)
            self.assertNotIn(b"fixture-credential", first_result)
