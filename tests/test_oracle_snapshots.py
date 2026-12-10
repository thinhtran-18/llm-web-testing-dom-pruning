"""Đối chiếu Oracle với các cặp snapshot trước–sau và bằng chứng giỏ hàng."""

import json
from pathlib import Path
import unittest

from test_oracle import TestOracle


ROOT = Path(__file__).resolve().parents[1]
CASE = json.loads((ROOT / "datasets/cases/gh-02-auramart.json").read_text(encoding="utf-8"))
CONDITIONS = CASE["steps"][0]["conditions"]
SAMSUNG = "cart_item_quantity_samsung_s24_ultra"
IPHONE = "cart_item_quantity_iphone_16"


class SnapshotOracleTests(unittest.TestCase):
    def setUp(self):
        """Chuẩn bị điều kiện tăng số lượng và cặp quan sát giỏ hàng trước–sau."""
        self.oracle = TestOracle(None)
        self.before = {SAMSUNG: {"present": True, "value": "1"}, IPHONE: {"present": True, "value": "1"}}
        self.after = {
            SAMSUNG: {"present": True, "value": "2"},
            IPHONE: {"present": True, "value": "1"},
        }

    def evaluate(self):
        """Chấm bước bằng bằng chứng fixture và trạng thái thực thi đang thiết lập."""
        return self.oracle.evaluate_conditions(
            CONDITIONS, before=self.before, after=self.after, action_ok=True
        )

    def test_both_conditions_pass(self):
        """Xác nhận Oracle trả PASS khi cả hai điều kiện giỏ hàng thỏa mãn."""
        self.assertEqual(self.evaluate(), "PASS")

    def test_wrong_quantity_is_onr(self):
        """Xác nhận lượng thay đổi sai được phân loại ONR khi có đủ bằng chứng."""
        self.after[SAMSUNG]["value"] = "1"
        self.assertEqual(self.evaluate(), "ONR")

    def test_missing_before_or_after_is_inconclusive(self):
        """Xác nhận thiếu snapshot trước hoặc sau dẫn đến kết luận chưa xác định."""
        self.before.clear()
        self.assertEqual(self.evaluate(), "INCONCLUSIVE")
        self.before[SAMSUNG] = {"present": True, "value": "1"}
        del self.after[IPHONE]
        self.assertEqual(self.evaluate(), "INCONCLUSIVE")

    def test_absence_must_be_explicitly_observed(self):
        """Xác nhận nút không xuất hiện trong snapshot chưa đủ để chứng minh vắng mặt."""
        condition = [{"condition_id": "remove", "target_object": SAMSUNG,
                      "comparison_operator": "is_hidden"}]
        self.after[SAMSUNG] = {"present": False, 'source_id': 'missing', 'source_observation_id': 'obs-1',
                               'proof': {'kind': 'presence', 'scope': 'cart', 'complete': True, 'observation_id': 'obs-1'}}
        self.assertEqual(self.oracle.evaluate_conditions(condition, after=self.after, action_ok=True), "PASS")
        del self.after[SAMSUNG]
        self.assertEqual(self.oracle.evaluate_conditions(condition, after=self.after, action_ok=True), "INCONCLUSIVE")

    def test_unproven_absence_cannot_pass_in_legacy_entry(self):
        """Đường gọi cũ cũng phải dùng cùng quy tắc bằng chứng vắng mặt."""
        condition = [{'condition_id': 'remove', 'target_object': SAMSUNG, 'comparison_operator': 'is_hidden'}]
        self.after[SAMSUNG] = {'present': False}
        self.assertEqual(self.oracle.evaluate_conditions(condition, after=self.after, action_ok=True), 'INCONCLUSIVE')

    def test_missing_later_condition_keeps_legacy_entry_inconclusive(self):
        """Không để phép so sánh trượt đầu che thiếu bằng chứng còn lại."""
        self.after[SAMSUNG]['value'] = '1'
        del self.after[IPHONE]
        self.assertEqual(self.evaluate(), 'INCONCLUSIVE')

    def test_unverified_action_cannot_pass(self):
        """Xác nhận thao tác chưa được xác minh không thể cho kết luận PASS."""
        self.assertEqual(self.oracle.evaluate_conditions(CONDITIONS, before=self.before, after=self.after), "INCONCLUSIVE")

    def test_network_500_alone_is_not_browser_crash(self):
        """Hàm demo cũng phân biệt lỗi HTTP với trang trình duyệt sập."""
        from playwright.sync_api import TimeoutError
        from types import SimpleNamespace
        def timeout(*args, **kwargs):
            """Mô phỏng chưa đạt trạng thái mạng ổn định trong hạn."""
            raise TimeoutError('timeout')
        oracle = TestOracle(SimpleNamespace(wait_for_load_state=timeout, url='http://localhost/'))
        oracle.trace_logs.append({'type': 'NetworkError', 'status': 500})
        self.assertEqual(oracle.oracle_url('/account'), 'INCONCLUSIVE')
        oracle.trace_logs.append({'type': 'Crash'})
        self.assertEqual(oracle.oracle_url('/account'), 'Crash')
