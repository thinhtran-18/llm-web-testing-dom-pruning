"""Không nhầm chưa kết luận với đúng đáp án khi Agent chưa tới kịch bản."""

import unittest
import json
import tempfile
from pathlib import Path
from report_step8 import oracle_metrics


class OracleReportTests(unittest.TestCase):
    """Mẫu số luôn có đủ lượt đã giao, kể cả lỗi API."""

    def test_verified_unknown_is_expected_only_for_missing_evidence_case(self):
        """INCONCLUSIVE hợp lệ của biến thể thiếu bằng chứng vẫn cần audit thật."""
        rows = [{'verdict': 'INCONCLUSIVE', 'expected_oracle': 'INCONCLUSIVE', 'audit_verified': True},
                {'verdict': 'INCONCLUSIVE', 'expected_oracle': 'INCONCLUSIVE', 'audit_verified': False},
                {'verdict': 'PASS', 'expected_oracle': 'ONR', 'audit_verified': True}]
        metrics = oracle_metrics(rows)
        self.assertEqual(metrics['assigned'], 3)
        self.assertEqual(metrics['expected_matches'], 1)
        self.assertEqual(metrics['incorrect_decisive'], 1)
        self.assertEqual(metrics['verified_scenarios'], 2)

    def test_audit_failure_is_separate_from_original_verdict(self):
        """Hậu kiểm lỗi không được thay đổi PASS gốc thành kết luận khác."""
        from run_step8 import audit_safely
        result = {'verdict': 'PASS', 'reason': 'all_steps_passed'}
        def failed_audit():
            """Mô phỏng lỗi nguồn đối chiếu sau lượt chạy."""
            raise RuntimeError('private details')
        original, truth, details = audit_safely(result, failed_audit)
        self.assertIsNone(truth)
        self.assertEqual(details, {'audit_error_type': 'RuntimeError'})
        self.assertEqual(original['verdict'], 'PASS')

    def test_scripted_decisions_are_not_missing_llm_usage(self):
        """Quyết định viết sẵn không phải lần gọi Gemini thiếu số liệu."""
        from report_step8 import write_report
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rows = [{'stage': 'scripted', 'mode': 'integration', 'verdict': 'PASS',
                     'expected_oracle': 'PASS', 'audit_verified': True, 'calls_missing_usage': 3}]
            config = {'model': 'test', 'prompt_version': 'test', 'dom_token_budget': 1, 'byte_limit': 1}
            (root / 'results.json').write_text(json.dumps(rows), encoding='utf-8')
            (root / 'configuration.json').write_text(json.dumps(config), encoding='utf-8')
            write_report(root)
            result = json.loads((root / 'analysis.json').read_text('utf-8'))
            self.assertIsNone(result['scripted:integration']['resources']['calls_missing_usage'])
