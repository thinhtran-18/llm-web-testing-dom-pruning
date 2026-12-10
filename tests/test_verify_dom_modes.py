"""Kiểm thử đơn vị cho công cụ đối chứng 4 chế độ cắt tỉa DOM (`verify_dom_modes.py`)."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from webtest.pruning.adapter import SnapshotPruner, serialize_dom
from webtest.pruning.tokenizer import DOMTokenizer


def _sample_gh06_frames():
    """Dựng hai snapshot mẫu GH-06 với trạng thái giỏ trước và sau thao tác."""
    before = {
        "observation_id": "obs-gh06-before",
        "url": "https://aura-mart-seven.vercel.app/vi/cart",
        "signals": {"crash": False, "pageerror": False},
        "nodes": [
            {
                "target_id": "n-1",
                "tag": "h1",
                "role": "heading",
                "name": "Giỏ hàng",
                "scope": "Giỏ hàng",
                "value": "Giỏ hàng",
                "actions": [],
                "target_object": "cart_heading",
                "present": True,
            },
            {
                "target_id": "n-2",
                "tag": "button",
                "role": "button",
                "name": "Xóa",
                "scope": "Điện thoại Samsung Galaxy S24 Ultra",
                "value": None,
                "actions": ["click"],
            },
            {
                "target_id": "n-3",
                "tag": "input",
                "role": "spinbutton",
                "name": "Số lượng",
                "scope": "Điện thoại Apple iPhone 16",
                "value": "1",
                "actions": ["click", "fill"],
                "target_object": "cart_item_quantity_iphone_16",
                "present": True,
            },
            {
                "target_id": "n-4",
                "tag": "meta",
                "role": "text",
                "name": "Samsung Galaxy S24 Ultra",
                "scope": "current_page:cart",
                "value": None,
                "actions": [],
                "target_object": "cart_item_presence_samsung_s24_ultra",
                "present": True,
                "visible": True,
                "source_observation_id": "obs-gh06-before",
                "proof": {
                    "kind": "presence",
                    "scope": "current_page:cart",
                    "complete": True,
                    "observation_id": "obs-gh06-before",
                },
            },
        ],
    }
    after = {
        "observation_id": "obs-gh06-after",
        "url": "https://aura-mart-seven.vercel.app/vi/cart",
        "signals": {"crash": False, "pageerror": False},
        "nodes": [
            {
                "target_id": "n-1",
                "tag": "h1",
                "role": "heading",
                "name": "Giỏ hàng",
                "scope": "Giỏ hàng",
                "value": "Giỏ hàng",
                "actions": [],
                "target_object": "cart_heading",
                "present": True,
            },
            {
                "target_id": "n-2",
                "tag": "input",
                "role": "spinbutton",
                "name": "Số lượng",
                "scope": "Điện thoại Apple iPhone 16",
                "value": "1",
                "actions": ["click", "fill"],
                "target_object": "cart_item_quantity_iphone_16",
                "present": True,
            },
            {
                "target_id": "n-3",
                "tag": "meta",
                "role": "text",
                "name": "Samsung Galaxy S24 Ultra",
                "scope": "current_page:cart",
                "value": None,
                "actions": [],
                "target_object": "cart_item_presence_samsung_s24_ultra",
                "present": False,
                "visible": False,
                "source_observation_id": "obs-gh06-after",
                "proof": {
                    "kind": "presence",
                    "scope": "current_page:cart",
                    "complete": True,
                    "observation_id": "obs-gh06-after",
                },
            },
        ],
    }
    return [before, after]


class VerifyDomModesTests(unittest.TestCase):
    """Kiểm chứng logic đọc snapshot, chấm bằng chứng step9-v1, đếm token và xuất báo cáo."""

    def test_evaluate_observation_evidence_validates_absence_witness_and_flags_missing(self):
        """Xác nhận phép đo nhận chứng cứ vắng mặt đủ nguồn và chỉ rõ điều kiện còn thiếu."""
        import verify_dom_modes

        case = json.loads((ROOT / "datasets/cases/gh-06-auramart.json").read_text("utf-8"))
        step = case["steps"][0]
        _, after = _sample_gh06_frames()

        obs_b = SnapshotPruner(mode="task_condition", token_budget=100000).prune(after, step)
        cov_b = verify_dom_modes.evaluate_observation_evidence(step, obs_b, "after")
        self.assertEqual(cov_b["valid_units"], 3)
        self.assertEqual(cov_b["total_units"], 3)
        self.assertEqual(cov_b["coverage"], 1.0)
        absence_unit = next(u for u in cov_b["units"] if u["target_object"] == "cart_item_presence_samsung_s24_ultra")
        self.assertTrue(absence_unit["valid"])
        self.assertIsNone(absence_unit["reason"])

        obs_a = SnapshotPruner(mode="task_only", token_budget=100000).prune(after, step)
        cov_a = verify_dom_modes.evaluate_observation_evidence(step, obs_a, "after")
        heading_unit = next(u for u in cov_a["units"] if u["target_object"] == "cart_heading")
        self.assertFalse(heading_unit["valid"])
        self.assertEqual(heading_unit["reason"], "missing_target")

        obs_a_tight = SnapshotPruner(mode="task_only", token_budget=120).prune(after, step)
        cov_a_tight = verify_dom_modes.evaluate_observation_evidence(step, obs_a_tight, "after")
        missing_absence = next(u for u in cov_a_tight["units"] if u["target_object"] == "cart_item_presence_samsung_s24_ultra")
        self.assertFalse(missing_absence["valid"])
        self.assertEqual(missing_absence["reason"], "missing_target")

    def test_load_snapshot_bundles_handles_single_frame_without_duplicating_after(self):
        """Xác nhận đầu vào một snapshot không bị nhân đôi thành trạng thái sau."""
        import verify_dom_modes

        before, _ = _sample_gh06_frames()
        with tempfile.TemporaryDirectory() as tmp:
            vdir = Path(tmp) / "verification" / "GH-06-none"
            vdir.mkdir(parents=True)
            (vdir / "snapshots.json").write_text(json.dumps([before]), encoding="utf-8")

            bundles = verify_dom_modes.load_snapshot_bundles(Path(tmp))
            self.assertEqual(len(bundles), 1)
            self.assertEqual(bundles[0]["case_id"], "GH-06")
            self.assertEqual(bundles[0]["phase"], "before")

    def test_load_snapshot_bundles_reads_step7_verification_layout(self):
        """Đọc cặp snapshot trước–sau từ cấu trúc tệp xác minh bước 7."""
        import verify_dom_modes

        frames = _sample_gh06_frames()
        with tempfile.TemporaryDirectory() as tmp:
            vdir = Path(tmp) / "verification" / "GH-06-none"
            vdir.mkdir(parents=True)
            (vdir / "snapshots.json").write_text(json.dumps(frames), encoding="utf-8")

            bundles = verify_dom_modes.load_snapshot_bundles(Path(tmp))
            self.assertEqual([(b["case_id"], b["phase"]) for b in bundles], [("GH-06", "before"), ("GH-06", "after")])

    def test_evaluate_bundle_offline_uses_byte_only_and_separates_regex_metrics(self):
        """Xác nhận chế độ ngoại tuyến áp trần byte và giữ riêng số đếm regex."""
        import verify_dom_modes

        _, after = _sample_gh06_frames()
        bundle = {"case_id": "GH-06", "variant": "none", "phase": "after", "snapshot": after}
        # Số đếm regex vẫn dùng được khi offline nhưng không thay số token mô hình.
        rows = verify_dom_modes.evaluate_bundle_four_modes(bundle, byte_budget=100000, counter=None)

        self.assertEqual([r["mode"] for r in rows], ["full", "tag_filter", "task_only", "task_condition"])
        for row in rows:
            self.assertIsNone(row["dom_tokens"])
            self.assertEqual(row["tokenizer"], "unavailable")
            self.assertIsNone(row["model_token_budget"])
            self.assertGreater(row["dom_bytes"], 0)
            self.assertGreater(row["regex_tokens"], 0)
            self.assertIn("legacy_line_regex_tokens", row)
            self.assertEqual(row["source_available_conditions"], 3)

        row_b = next(r for r in rows if r["mode"] == "task_condition")
        case = json.loads((ROOT / "datasets/cases/gh-06-auramart.json").read_text("utf-8"))
        obs_b = SnapshotPruner(mode="task_condition", token_budget=100000).prune(after, case["steps"][0])
        self.assertEqual(row_b["regex_tokens"], DOMTokenizer.count_tokens(serialize_dom(obs_b)))

    def test_evaluate_bundle_with_counter_sweeps_three_token_budgets(self):
        """Đối chiếu số tổ hợp kiểm tra và trạng thái vượt trần khi quét ba mức token."""
        import verify_dom_modes

        _, after = _sample_gh06_frames()
        bundle = {"case_id": "GH-06", "variant": "none", "phase": "after", "snapshot": after}

        def counter(text, *, remaining_s=None):
            """Trả số token dựa trên số nút để mô phỏng mức chi phí xác định."""
            data = json.loads(text)
            return 200 + len(data["nodes"]) * 400

        rows = verify_dom_modes.evaluate_bundle_four_modes(
            bundle,
            byte_budget=100000,
            token_budgets=(1000, 3000, 6000),
            counter=counter,
        )
        self.assertEqual(len(rows), 12)
        full_1000 = next(r for r in rows if r["mode"] == "full" and r["model_token_budget"] == 1000)
        self.assertTrue(full_1000["full_budget_exceeded"])
        self.assertEqual(full_1000["budget_overflow_kind"], "token")
        self.assertEqual(full_1000["retained_nodes"], len(after["nodes"]))

    def test_write_dom_modes_report_creates_json_csv_and_markdown(self):
        """Xác nhận báo cáo đối chứng sinh dữ liệu JSON, bảng CSV và mô tả Markdown."""
        import verify_dom_modes

        _, after = _sample_gh06_frames()
        bundle = {"case_id": "GH-06", "variant": "none", "phase": "after", "snapshot": after}
        rows = verify_dom_modes.evaluate_bundle_four_modes(bundle, byte_budget=100000, counter=None)

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "dom_modes_test"
            report_path = verify_dom_modes.write_dom_modes_report(out, {"byte_budget": 100000, "modes": ["full", "tag_filter", "task_only", "task_condition"]}, rows)
            self.assertTrue((out / "configuration.json").is_file())
            self.assertTrue((out / "results.json").is_file())
            self.assertTrue((out / "results.csv").is_file())
            self.assertTrue(report_path.is_file())
            md = report_path.read_text("utf-8")
            self.assertIn("task_condition", md)
            self.assertIn("GH-06", md)

    def test_cli_snapshot_dir_archives_snapshots_for_offline_repro(self):
        """Xác nhận CLI lưu lại snapshot đầu vào để có thể tái lập ngoại tuyến."""
        import verify_dom_modes

        frames = _sample_gh06_frames()
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "input_snaps" / "verification" / "GH-06-none"
            src.mkdir(parents=True)
            (src / "snapshots.json").write_text(json.dumps(frames), encoding="utf-8")
            out = Path(tmp) / "run_out"
            rc = verify_dom_modes.main(["--snapshot-dir", str(Path(tmp) / "input_snaps"), "--output", str(out)])
            self.assertEqual(rc, 0)
            archived = out / "snapshots" / "GH-06-none" / "snapshots.json"
            self.assertTrue(archived.is_file())
            cfg = json.loads((out / "configuration.json").read_text("utf-8"))
            self.assertEqual(cfg["source_kind"], "snapshots")
            # Re-running directly on the output folder must succeed offline
            out2 = Path(tmp) / "repro_out"
            rc2 = verify_dom_modes.main(["--snapshot-dir", str(out), "--output", str(out2)])
            self.assertEqual(rc2, 0)

    def test_generate_docx_has_no_raw_latex_or_backticks(self):
        """Kiểm tra tài liệu Word đã kết xuất biểu thức và mã thay vì để lại cú pháp thô."""
        from docx import Document
        sys.path.insert(0, str(ROOT / "docs"))
        import generate_huy_stage34_report

        with tempfile.TemporaryDirectory() as tmp:
            out_docx = Path(tmp) / "test_stage34.docx"
            generate_huy_stage34_report.build_docx(ROOT / "docs/bao-cao-giai-doan-3-4-huy.md", out_docx)
            doc = Document(str(out_docx))
            texts = [p.text for p in doc.paragraphs]
            for tbl in doc.tables:
                for row in tbl.rows:
                    for cell in row.cells:
                        texts.append(cell.text)
            joined = "\n".join(texts)
            self.assertNotIn("`", joined)
            for latex_marker in ("\\text{", "\\le ", "\\cup", "\\dots", "$S =", "$B_", "$O("):
                self.assertNotIn(latex_marker, joined)


if __name__ == "__main__":
    unittest.main()
