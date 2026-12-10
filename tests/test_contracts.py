"""Xác minh các ca mẫu, nhãn và lệnh trình duyệt theo JSON Schema của dự án."""

import json
from pathlib import Path
import unittest

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]

def read_json(path):
    """Đọc nội dung JSON của hợp đồng hoặc ca mẫu bằng UTF-8."""
    return json.loads(path.read_text(encoding="utf-8"))


class ContractTests(unittest.TestCase):
    def setUp(self):
        """Nạp trình xác thực cho hợp đồng ca kiểm thử và lệnh thao tác."""
        self.action = self.validator_for("agent-action")
        self.case = self.validator_for("test-case")

    def validator_for(self, name):
        """Tạo trình xác thực Draft 2020-12 cho hợp đồng JSON được yêu cầu."""
        schema = read_json(ROOT / "contracts" / f"{name}.schema.json")
        Draft202012Validator.check_schema(schema)
        return Draft202012Validator(schema)

    def test_examples_match_case_schema_and_labels(self):
        """Đối chiếu cấu trúc ca mẫu và tập nhãn kỳ vọng với các hợp đồng."""
        labels = read_json(ROOT / "datasets" / "labels" / "pilot.json")
        cases = [read_json(ROOT / "datasets" / "cases" / f"{label['case_id']}.json") for label in labels]
        self.assertEqual(len(cases), 3)
        for case in cases:
            with self.subTest(case_id=case["case_id"]):
                self.case.validate(case)
                step_ids = [step["step_id"] for step in case["steps"]]
                self.assertEqual(len(step_ids), len(set(step_ids)))
                for step in case["steps"]:
                    self.assertLessEqual(step["wait"]["settle_ms"], step["wait"]["timeout_ms"])
        self.assertCountEqual([case["case_id"] for case in cases], [label["case_id"] for label in labels])
        self.assertCountEqual([label["fault"]["expected_verdict"] for label in labels], ["ONR", "NLE", "CRASH"])

    def test_gh02_has_two_valid_conditions(self):
        """Xác nhận bước GH-02 mô tả đủ hai điều kiện kiểm tra giỏ hàng."""
        case = read_json(ROOT / "datasets" / "cases" / "gh-02-auramart.json")
        self.case.validate(case)
        self.assertEqual(len(case["steps"][0]["conditions"]), 2)

    def test_click_uses_current_snapshot_reference(self):
        """Xác nhận lệnh click mang mã quan sát và mã nút hợp lệ."""
        self.action.validate({
            "schema_version": "0.1",
            "observation_id": "obs-1",
            "action": "click",
            "target_id": "n-21",
        })

    def test_fill_requires_value(self):
        """Xác nhận hợp đồng lệnh fill bắt buộc có giá trị nhập."""
        command = {
            "schema_version": "0.1",
            "observation_id": "obs-1",
            "action": "fill",
            "target_id": "n-22",
        }
        self.assertFalse(self.action.is_valid(command))
        self.action.validate({**command, "value": ""})
