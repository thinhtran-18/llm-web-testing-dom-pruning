"""Báo cáo luôn giữ các lượt chưa kết luận trong mẫu số."""

import unittest
from src.webtest.runner.measurement import summarize


class ReportTests(unittest.TestCase):
    """Kiểm tỷ lệ phát hiện, cảnh báo sai và độ phủ kết luận."""

    def test_inconclusive_fault_is_missed_in_end_to_end_recall(self):
        """Một lỗi phát hiện trên hai lỗi có thật tương ứng recall 1/2."""
        rows = [{'label': 'ONR', 'verdict': 'ONR'},
                {'label': 'NLE', 'verdict': 'INCONCLUSIVE'},
                {'label': 'PASS', 'verdict': 'ONR'},
                {'label': 'PASS', 'verdict': 'PASS'}]
        result = summarize(rows)
        self.assertEqual(result['fault_recall'], .5)
        self.assertEqual(result['false_alarm_rate'], .5)
        self.assertEqual(result['conclusion_rate'], .75)

    def test_unverified_label_is_reported_but_not_scored(self):
        """Chưa xác minh được nhãn thì không gán lỗi API thành lỗi ứng dụng."""
        result = summarize([{'label': None, 'verdict': 'INCONCLUSIVE'}])
        self.assertEqual(result['runs'], 1)
        self.assertEqual(result['scored_runs'], 0)
        self.assertIsNone(result['fault_recall'])

    def test_yield_keeps_fault_scenario_that_agent_never_reached(self):
        """Tỷ lệ đầu-cuối vẫn có mẫu chưa tới điểm tiêm lỗi."""
        rows = [{'intended_label': 'ONR', 'label': 'ONR', 'verdict': 'ONR', 'fault': {'injected': True}},
                {'intended_label': 'ONR', 'label': None, 'verdict': 'INCONCLUSIVE', 'fault': {'injected': False}}]
        result = summarize(rows)
        self.assertEqual(result['fault_recall'], 1)
        self.assertEqual(result['fault_scenario_yield'], .5)
        self.assertEqual(result['fault_injection_rate'], .5)

    def test_checkout_audit_rejects_wrong_quantities_even_if_arithmetic_matches(self):
        """Mã sản phẩm có chữ số không được xem là số lượng hiển thị."""
        from run_step7 import checkout_label
        rows = [('Điện thoại Samsung Galaxy S24 Ultra', '1 × 19.990.000 ₫'),
                ('Điện thoại Apple iPhone 16', '1 × 17.990.000 ₫')]
        self.assertIsNone(checkout_label(rows, 57970000, 30000, 58000000))
        rows[0] = ('Điện thoại Samsung Galaxy S24 Ultra', '2 × 19.990.000 ₫')
        self.assertEqual(checkout_label(rows, 57970000, 30000, 58000000), 'PASS')
        self.assertEqual(checkout_label(rows, 57970000, 30000, 40010000), 'ONR')
