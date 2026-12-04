"""Kiểm tra hợp đồng Agent và chuyển đổi ca trước khi thực thi."""

import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


class Step6ContractsTests(unittest.TestCase):
    """Kiểm tra dữ liệu từ Agent trước ranh giới trình duyệt."""

    def setUp(self):
        """Tạo snapshot nhỏ với một đích điền được cấp."""
        from webtest.runner.validation import validate_action, validate_decision
        from webtest.runner.cases import normalize_case
        self.validate = validate_action
        self.decision = validate_decision
        self.normalize = normalize_case
        self.obs = {"observation_id": "obs-1", "nodes": [
            {"target_id": "n-1", "role": "textbox", "actions": ["fill"]}
        ]}
        self.action = {"schema_version": "0.1", "observation_id": "obs-1",
                       "target_id": "n-1", "action": "fill", "value": "a"}

    def test_reject_stale_unknown_and_unsupported_target(self):
        """Chỉ lệnh đúng snapshot, đích và khả năng mới được thực thi."""
        self.assertEqual(self.validate(self.action, self.obs), self.action)
        for patch in ({"observation_id": "old"}, {"target_id": "hidden"},
                      {"action": "click"}, {"extra": "not allowed"}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                self.validate({**self.action, **patch}, self.obs)

    def test_duplicate_target_is_rejected(self):
        """Hai bản ghi cùng ID phải bị từ chối thay vì chọn bản đầu."""
        self.obs["nodes"].append(copy.deepcopy(self.obs["nodes"][0]))
        with self.assertRaises(ValueError):
            self.validate(self.action, self.obs)

    def test_four_decisions_and_unknown_fields(self):
        """Lệnh hành động được bọc ngoài và ba quyết định dừng/quan sát."""
        for kind in ("observe", "finish", "blocked"):
            self.assertEqual(self.decision({"kind": kind})["kind"], kind)
        self.decision({"kind": "act", "action": self.action})
        for bad in ({"kind": "execute_js"}, {"kind": "finish", "verdict": "PASS"},
                    {"kind": "act"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.decision(bad)

    def test_normalize_legacy_and_multicondition(self):
        """Giữ ngữ nghĩa ca cũ, không sửa dữ liệu nguồn tại chỗ."""
        old = json.loads((ROOT / 'datasets/cases/cart-quantity.json').read_text('utf-8'))
        saved = copy.deepcopy(old)
        result = self.normalize(old)
        self.assertEqual(old, saved)
        self.assertEqual(result['steps'][0]['conditions'][0]['comparison_operator'], 'increase')
        self.assertEqual(result['steps'][0]['conditions'][0]['expected_value'], 1)
        newer = json.loads((ROOT / 'datasets/cases/gh-02-auramart.json').read_text('utf-8'))
        self.assertEqual(len(self.normalize(newer)['steps'][0]['conditions']), 2)

    def test_duplicate_steps_or_conditions_and_bad_wait(self):
        """Các ID trùng và thời gian chờ sai đều thất bại trước lượt chạy."""
        raw = json.loads((ROOT / 'datasets/cases/gh-02-auramart.json').read_text('utf-8'))
        bad = copy.deepcopy(raw)
        bad['steps'].append(copy.deepcopy(bad['steps'][0]))
        with self.assertRaises(ValueError):
            self.normalize(bad)
        bad = copy.deepcopy(raw)
        bad['steps'][0]['conditions'].append(copy.deepcopy(bad['steps'][0]['conditions'][0]))
        with self.assertRaises(ValueError):
            self.normalize(bad)
        raw['steps'][0]['wait']['settle_ms'] = 11000
        with self.assertRaises(ValueError):
            self.normalize(raw)

    def test_new_cases_match_schema(self):
        """Hai ca AuraMart mới phải đọc qua cùng đường chuẩn hóa."""
        for name in ('dn-01-auramart', 'tt-03-auramart'):
            data = json.loads((ROOT / f'datasets/cases/{name}.json').read_text('utf-8'))
            self.assertTrue(self.normalize(data)['steps'][0]['conditions'])


if __name__ == '__main__':
    unittest.main()
