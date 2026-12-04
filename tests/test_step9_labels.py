"""Nhãn đối chiếu độc lập với verdict và không mất dấu các lượt thất bại."""

import unittest
from src.webtest.evaluation.records import normalize_record


class LabelTests(unittest.TestCase):
    """Bản chuẩn chưa kết luận không thành lỗi; nhãn dự kiến chưa phải lỗi thật."""

    def normalize(self, **changes):
        """Dùng fixture chuẩn bị đã xác nhận và nguồn tham chiếu độc lập."""
        row = {'case_id': 'GH-06', 'variant': 'none', 'stage': 'llm', 'mode': 'task_only', 'repeat': 1,
               'verdict': 'INCONCLUSIVE', 'reason': 'api_error', 'expected_application': 'PASS',
               'expected_oracle': 'PASS', 'audit_verified': False, 'application_observed': None,
               'fault': {'injected': False, 'primary_requested': False}, **changes}
        ref = {'verified': True, 'application_label': row['expected_application'], 'path': 'reference.json'}
        return normalize_record(row, adapter='step8', run_id='run-1', cohort='main', config={}, reference=ref,
                                events=[{'event': 'configuration', 'fixture': {'case_id': 'GH-06'}}],
                                source_path='results.json', row_index=0)

    def test_clean_api_failure_stays_clean_unconcluded(self):
        """Input chuẩn hợp lệ và nguồn tham chiếu sạch vẫn thuộc U_clean."""
        row = self.normalize()
        self.assertEqual(row['application_label'], 'PASS')
        self.assertEqual(row['verdict'], 'INCONCLUSIVE')
        self.assertEqual(row['label_status'], 'AUTO_REFERENCE')

    def test_alert_does_not_change_clean_reference_label(self):
        """Không gỡ nhãn sạch chỉ vì hệ thống báo lỗi, tránh làm mất FP."""
        row = self.normalize(verdict='ONR', reason='conditions_mismatch')
        self.assertEqual(row['application_label'], 'PASS')

    def test_intended_fault_without_injection_is_unverified(self):
        """Đặt tên lỗi không đủ để đưa vào mẫu số lỗi thực sự xuất hiện."""
        row = self.normalize(variant='DELETE_NO_EFFECT', expected_application='ONR', expected_oracle='ONR')
        self.assertIsNone(row['application_label'])
        self.assertEqual(row['intended_label'], 'ONR')

    def test_error_after_confirmed_injection_keeps_fault_label(self):
        """Không loại FN chỉ vì API lỗi sau khi lỗi ứng dụng đã được tiêm."""
        row = self.normalize(variant='DELETE_NO_EFFECT', expected_application='ONR', expected_oracle='ONR',
                             fault={'injected': True, 'primary_requested': True})
        self.assertEqual(row['application_label'], 'ONR')

    def test_filtered_is_clean_application_with_unknown_oracle_expectation(self):
        """Đáp án Oracle chưa kết luận không biến ứng dụng thành bị lỗi."""
        row = self.normalize(variant='FILTERED', expected_oracle='INCONCLUSIVE', reason='missing_before')
        self.assertEqual(row['application_label'], 'PASS')
        self.assertEqual(row['expected_oracle'], 'INCONCLUSIVE')

    def test_conflicting_fault_observation_is_disputed(self):
        """Nhãn bất đồng cần xem lại, không tự chọn cho hợp verdict."""
        row = self.normalize(variant='DELETE_NO_EFFECT', expected_application='ONR', expected_oracle='ONR',
                             application_observed='PASS', fault={'injected': True})
        self.assertIsNone(row['application_label'])
        self.assertEqual(row['label_status'], 'DISPUTED')
